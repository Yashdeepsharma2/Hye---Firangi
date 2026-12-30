"""Login/session-lock tests; live MongoDB test is opt-in."""
import asyncio
import copy
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.rate_limiter import Decision
from app.core.security import hash_password, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import LoginRequest, SignupVerificationRequest
from app.models.user import User
from app.services.login import (InvalidCredentials, LoginService, LoginUnavailable,
                                PasswordVerifyPool, SessionAlreadyActive, _DUMMY_HASH)

EMAIL, SECRET, PASSWORD = "test@example.com", "s" * 40, "a-long-test-password"
HASH = hash_password(PASSWORD)


def run(coro):
    return asyncio.run(coro)


def user_record(**overrides):
    now = datetime.now(timezone.utc)
    if overrides.get("active_session_id") is not None:
        overrides.setdefault("session_last_activity_at", now)
    return User(_id=ObjectId(), name="Asha", age=25, mobile="+919876543210", email=EMAIL,
                password_hash=HASH, email_verified=True, created_at=now, **overrides).to_mongo()


def _matches(doc, query):
    for key, value in query.items():
        if key == "$or":
            if not any(_matches(doc, item) for item in value):
                return False
        elif key == "$expr":
            from test_owner_login import expression
            if not expression(doc, value):
                return False
        elif isinstance(value, dict) and "$type" in value:
            found = doc.get(key)
            typ = str if value["$type"] == "string" else datetime
            if not isinstance(found, typ):
                return False
        elif doc.get(key) != value:
            return False
    return True


class FakeUsers:
    def __init__(self, records):
        self.records, self.lock = records, asyncio.Lock()
        self.fail_read = self.fail_write = self.unknown_commit = False
        self.before_update = None
        self.options = None
    def with_options(self, **kwargs):
        self.options = kwargs
        return self
    async def find_one(self, query):
        if self.fail_read:
            raise RuntimeError("private database connection")
        for doc in self.records:
            if _matches(doc, query):
                return copy.deepcopy(doc)
        return None
    async def find_one_and_update(self, query, update, *, return_document):
        async with self.lock:
            if self.before_update:
                self.before_update(self.records)
                self.before_update = None
            if self.fail_write:
                raise RuntimeError("private database write")
            for doc in self.records:
                if _matches(doc, query):
                    doc.update(update["$set"])
                    for key in update["$currentDate"]:
                        doc[key] = datetime.now(timezone.utc)
                    if self.unknown_commit:
                        raise RuntimeError("write outcome unknown")
                    return copy.deepcopy(doc)
        return None


class FakeDB:
    def __init__(self, records=None):
        self.users = FakeUsers(records if records is not None else [user_record()])
    def __getitem__(self, name):
        assert name == "users"
        return self.users


def service(db, workers=2):
    return LoginService(db, secret=SecretStr(SECRET), hash_workers=workers)


def test_success_session_claims_and_metadata():
    async def scenario():
        db = FakeDB()
        svc = service(db)
        token = await svc.login(email=EMAIL, password=PASSWORD, phone_label="Android phone")
        claims = verify_access_token(token, secret=SECRET)
        user = db.users.records[0]
        assert claims["session_id"] == user["active_session_id"]
        assert claims["session_version"] == user["session_version"] == 1
        assert claims["role"] == "user" and claims["email"] == EMAIL
        assert user["session_phone_label"] == "Android phone" and user["session_started_at"].tzinfo
        assert user["session_expires_at"].timestamp() == claims["exp"]
        assert db.users.options["write_concern"].document == {"w": "majority"}
        await svc.close()
    run(scenario())


def test_valid_credentials_active_session_conflict_redacts_time():
    async def scenario():
        started = datetime(2026, 3, 12, 8, 24, 55, tzinfo=timezone.utc)
        db = FakeDB([user_record(active_session_id=str(uuid.uuid4()), session_version=1,
                                 session_expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                                 session_started_at=started, session_phone_label="Android phone")])
        svc = service(db)
        with pytest.raises(SessionAlreadyActive) as error:
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert error.value.phone_label == "Android phone"
        assert error.value.started_at_utc_hour == "2026-03-12T08:00:00Z"
        with pytest.raises(InvalidCredentials):
            await svc.login(email=EMAIL, password="wrong-password", phone_label="My phone")
        await svc.close()
    run(scenario())


def test_legacy_active_session_uses_unknown_label_and_time():
    async def scenario():
        db = FakeDB([user_record(active_session_id=str(uuid.uuid4()), session_version=1,
                                 session_expires_at=datetime.now(timezone.utc) + timedelta(hours=1))])
        svc = service(db)
        with pytest.raises(SessionAlreadyActive) as error:
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert error.value.phone_label == "Unknown phone" and error.value.started_at_utc_hour is None
        await svc.close()
    run(scenario())


def test_expired_session_replaced_with_incremented_version():
    async def scenario():
        old_id = str(uuid.uuid4())
        db = FakeDB([user_record(active_session_id=old_id, session_version=2,
                                 session_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))])
        svc = service(db)
        token = await svc.login(email=EMAIL, password=PASSWORD, phone_label="Other phone")
        claims = verify_access_token(token, secret=SECRET)
        assert claims["session_version"] == 3 and claims["session_id"] != old_id
        await svc.close()
    run(scenario())


@pytest.mark.parametrize("kind", ["missing", "incorrect", "unverified", "banned"])
def test_invalid_credentials_generic(kind):
    async def scenario():
        db = FakeDB([] if kind == "missing" else None)
        if kind == "unverified":
            db.users.records[0]["email_verified"] = False
        if kind == "banned":
            db.users.records[0]["is_banned"] = True
        svc = service(db)
        with pytest.raises(InvalidCredentials):
            await svc.login(email=EMAIL, password="wrong" if kind == "incorrect" else PASSWORD,
                            phone_label="My phone")
        assert all(record["active_session_id"] is None for record in db.users.records)
        await svc.close()
    run(scenario())


def test_missing_user_performs_dummy_password_verification(monkeypatch):
    seen = []
    def fake_verify(password, digest):
        seen.append(digest)
        return True  # A correct dummy password must still not authenticate.
    monkeypatch.setattr("app.services.login.verify_password", fake_verify)
    async def scenario():
        svc = service(FakeDB([]))
        with pytest.raises(InvalidCredentials):
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert seen == [_DUMMY_HASH]
        await svc.close()
    run(scenario())


def test_concurrent_password_logins_issue_only_one_session():
    async def scenario():
        db = FakeDB()
        services = [service(db) for _ in range(6)]
        outcomes = await asyncio.gather(*(svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
                                          for svc in services), return_exceptions=True)
        assert sum(isinstance(item, str) for item in outcomes) == 1
        assert all(isinstance(item, (str, SessionAlreadyActive, LoginUnavailable)) for item in outcomes)
        assert db.users.records[0]["session_version"] == 1
        await asyncio.gather(*(svc.close() for svc in services))
    run(scenario())


def test_password_change_during_verification_does_not_issue_token():
    async def scenario():
        db = FakeDB()
        db.users.before_update = lambda records: records[0].update(password_hash=hash_password("different-password"))
        svc = service(db)
        with pytest.raises(LoginUnavailable):
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert db.users.records[0]["active_session_id"] is None
        await svc.close()
    run(scenario())


@pytest.mark.parametrize("failure", ["read", "write", "unknown"])
def test_database_errors_fail_closed_and_unknown_write_can_strand_session(failure):
    async def scenario():
        db = FakeDB()
        setattr(db.users, {"read": "fail_read", "write": "fail_write", "unknown": "unknown_commit"}[failure], True)
        svc = service(db)
        with pytest.raises(LoginUnavailable) as exc:
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert "private" not in str(exc.value)
        assert (db.users.records[0]["active_session_id"] is not None) == (failure == "unknown")
        await svc.close()
    run(scenario())


@pytest.mark.parametrize("state", ["no_expiry", "no_session_with_expiry"])
def test_inconsistent_session_metadata_fails_closed(state):
    async def scenario():
        user = user_record()
        if state == "no_expiry":
            user.update(active_session_id=str(uuid.uuid4()), session_version=1, session_expires_at=None)
        else:
            user.update(session_expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
        db, svc = FakeDB([user]), None
        svc = service(db)
        with pytest.raises(LoginUnavailable):
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert user["session_version"] == (1 if state == "no_expiry" else 0)
        await svc.close()
    run(scenario())


def test_password_pool_retains_slot_after_cancellation(monkeypatch):
    started, release = threading.Event(), threading.Event()
    def fake_verify(password, digest):
        started.set()
        release.wait(3)
        return True
    monkeypatch.setattr("app.services.login.verify_password", fake_verify)
    async def scenario():
        pool = PasswordVerifyPool(1)
        task = asyncio.create_task(pool.verify("password", HASH))
        assert await asyncio.to_thread(started.wait, 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        with pytest.raises(LoginUnavailable):
            await pool.verify("another", HASH)
        release.set()
        await pool.close()
    run(scenario())


@pytest.mark.parametrize("bad", ["private-device-123456789", "My custom phone", "My phone\n", "", 1])
def test_phone_labels_are_fixed_choices_without_identifiers(bad):
    with pytest.raises(ValidationError):
        LoginRequest(email=EMAIL, password=PASSWORD, phone_label=bad)
    with pytest.raises(ValidationError):
        SignupVerificationRequest(email=EMAIL, otp="012345", phone_label=bad)


class Limiter:
    def __init__(self):
        self.allowed, self.calls = True, []
    async def check(self, action, *, ip, email):
        self.calls.append((action, email))
        return Decision(self.allowed, 13)


class RouteService:
    def __init__(self):
        self.mode, self.calls = "success", []
    async def login(self, *, email, password, phone_label):
        self.calls.append((email, phone_label))
        if self.mode == "invalid":
            raise InvalidCredentials()
        if self.mode == "error":
            raise LoginUnavailable("private database error")
        if self.mode == "active":
            raise SessionAlreadyActive(phone_label="Android phone", started_at_utc_hour="2026-03-12T08:00:00Z")
        return "private-access-token"


def test_http_login_rate_limit_conflict_and_redaction():
    app = create_app(Settings(_env_file=None))
    limiter, svc = Limiter(), RouteService()
    app.state.rate_limiter, app.state.login_service = limiter, svc
    client = TestClient(app, client=("127.0.0.1", 1234))
    body = {"email": "TEST@EXAMPLE.COM", "password": PASSWORD, "phone_label": "My phone"}
    result = client.post("/auth/login", json=body)
    assert result.status_code == 200 and result.json()["access_token"] == "private-access-token"
    assert result.headers["cache-control"] == "no-store" and limiter.calls == [("login", EMAIL)]
    svc.mode = "active"
    result = client.post("/auth/login", json=body)
    assert result.status_code == 409 and result.json()["error"]["code"] == "SESSION_ALREADY_ACTIVE"
    assert result.json()["session"] == {"phone_label": "Android phone", "started_at_utc_hour": "2026-03-12T08:00:00Z"}
    assert PASSWORD not in result.text and EMAIL not in result.text and result.headers["cache-control"] == "no-store"
    assert result.headers["x-request-id"] == result.json()["error"]["request_id"]
    svc.mode = "invalid"
    result = client.post("/auth/login", json=body)
    assert result.status_code == 401 and result.json()["error"]["code"] == "INVALID_CREDENTIALS"
    svc.mode = "error"
    result = client.post("/auth/login", json=body)
    assert result.status_code == 503 and "private" not in result.text
    limiter.allowed = False
    before = len(svc.calls)
    result = client.post("/auth/login", json=body)
    assert result.status_code == 429 and result.headers["retry-after"] == "13" and len(svc.calls) == before
    app.state.login_service = None
    limiter.allowed = True
    assert client.post("/auth/login", json=body).status_code == 503
    assert client.post("/auth/login", json={**body, "phone_label": "device-123456"}).status_code == 422


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_mongo_atomic_login_conflict():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_login_test_" + uuid.uuid4().hex
        db, services = client[name], []
        try:
            await create_indexes(db)
            await db.users.insert_one(user_record())
            services = [service(db) for _ in range(6)]
            outcomes = await asyncio.gather(*(svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
                                              for svc in services), return_exceptions=True)
            assert sum(isinstance(value, str) for value in outcomes) == 1
            assert all(isinstance(value, (str, SessionAlreadyActive, LoginUnavailable)) for value in outcomes)
            record = await db.users.find_one({"email": EMAIL})
            assert record["session_version"] == 1 and record["active_session_id"] is not None
        finally:
            await asyncio.gather(*(svc.close() for svc in services))
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_lifespan_registers_login_without_smtp(monkeypatch):
    class Mongo:
        def __init__(self, uri):
            self.db = None
        async def connect(self):
            self.db = FakeDB()
        def close(self):
            self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET,
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        assert isinstance(app.state.login_service, LoginService)
        assert app.state.signup_service is None
    assert app.state.login_service is None


def test_unencodable_password_rejected_as_validation_error():
    with pytest.raises(ValidationError):
        LoginRequest(email=EMAIL, password="\ud800")


def test_service_rejects_untrusted_phone_labels():
    async def scenario():
        db, svc = FakeDB(), None
        svc = service(db)
        with pytest.raises(LoginUnavailable):
            await svc.login(email=EMAIL, password=PASSWORD, phone_label="device-123456")
        assert db.users.records[0]["active_session_id"] is None
        await svc.close()
    run(scenario())
