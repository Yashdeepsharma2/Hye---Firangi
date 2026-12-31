"""Mocked transaction behavior and optional live replica-set verification tests."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.rate_limiter import Decision
from app.core.security import hash_verification_value, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import SignupVerificationRequest
from app.models.email_otp import EmailOTP
from app.models.user import User
from app.services.brevo_smtp import render_message
from app.services.signup_verification import SignupVerificationService, VerificationUnavailable

SECRET = "s" * 40
EMAIL = "test@example.com"
OTP = "012345"
NOW = datetime.now(timezone.utc)


def run(coro):
    return asyncio.run(coro)


def records():
    user_id = ObjectId()
    user = User(_id=user_id, name="Asha", age=25, mobile="+919876543210", email=EMAIL,
                password_hash="$argon2id$v=19$exampleplaceholder", created_at=NOW,
                unverified_expires_at=NOW + timedelta(hours=24)).to_mongo()
    otp = EmailOTP(_id=ObjectId(), email=EMAIL, purpose="signup", user_id=str(user_id),
                   otp_hash=hash_verification_value(OTP, secret=SECRET, purpose="signup", subject=EMAIL),
                   created_at=NOW, expires_at=NOW + timedelta(minutes=10)).to_mongo()
    return user, otp


def _expr(doc, value):
    if isinstance(value, dict) and any(key in value for key in ("$type", "$eq", "$in", "$or")):
        from test_owner_login import expression
        return expression(doc, value)
    if isinstance(value, str):
        if value == "$$NOW":
            return datetime.now(timezone.utc)
        if value.startswith("$"):
            return doc.get(value[1:])
        return value
    if not isinstance(value, dict):
        return value
    if "$and" in value:
        return all(_expr(doc, item) for item in value["$and"])
    if "$gt" in value or "$lte" in value:
        op = "$gt" if "$gt" in value else "$lte"
        a, b = (_expr(doc, item) for item in value[op])
        return a is not None and b is not None and (a > b if op == "$gt" else a <= b)
    if "$ifNull" in value:
        a, b = value["$ifNull"]
        result = _expr(doc, a)
        return result if result is not None else _expr(doc, b)
    if "$subtract" in value:
        a, b = value["$subtract"]
        return _expr(doc, a) - timedelta(milliseconds=_expr(doc, b))
    raise AssertionError("unexpected expression")


def _mongo_equal(actual, expected):
    # Simplified Mongo scalar-vs-array equality, for fault-injection tests only.
    if isinstance(actual, list) and not isinstance(expected, list):
        return any(_mongo_equal(element, expected) for element in actual)
    if isinstance(actual, bool) != isinstance(expected, bool):
        return False
    return actual == expected


def matches(doc, query):
    for key, value in query.items():
        if key == "$expr":
            if not _expr(doc, value):
                return False
        elif isinstance(value, dict) and "$in" in value:
            if not any(_mongo_equal(doc.get(key), item) for item in value["$in"]):
                return False
        elif not _mongo_equal(doc.get(key), value):
            return False
    return True


class FakeCollection:
    def __init__(self, db, name):
        self.db, self.name = db, name

    def with_options(self, **kwargs):
        return self

    async def find_one(self, query, *, session=None, sort=None):
        items = [doc for doc in self.db.docs[self.name] if matches(doc, query)]
        if sort:
            items.sort(key=lambda doc: (doc["created_at"], doc["_id"]), reverse=True)
        return copy.deepcopy(items[0]) if items else None

    def find(self, query, projection, *, session):
        entries = [{"otp_hash": item.get("otp_hash")} for item in self.db.docs[self.name] if matches(item, query)]
        class Cursor:
            def limit(self, value):
                self.maximum = value
                return self
            async def to_list(self, length):
                return copy.deepcopy(entries[:min(length, self.maximum)])
        return Cursor()

    async def find_one_and_update(self, query, update, *, session, return_document):
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                for key, val in update.get("$inc", {}).items():
                    doc[key] = doc.get(key, 0) + val
                for key in update.get("$currentDate", {}):
                    doc[key] = datetime.now(timezone.utc)
                return copy.deepcopy(doc)
        return None

    async def insert_one(self, doc, *, session):
        if self.db.insert_fails:
            raise RuntimeError("private insert failure")
        self.db.docs[self.name].append(copy.deepcopy(doc))

    async def update_one(self, query, update, *, session):
        if self.name == "users" and self.db.user_update_fails:
            return SimpleNamespace(matched_count=0)
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                for key, val in update.get("$inc", {}).items():
                    doc[key] += val
                doc.update(update.get("$set", {}))
                for key in update.get("$currentDate", {}):
                    doc[key] = datetime.now(timezone.utc)
                for key in update.get("$unset", {}):
                    doc.pop(key, None)
                return SimpleNamespace(matched_count=1)
        return SimpleNamespace(matched_count=0)


class FakeSession:
    def __init__(self, db):
        self.db = db
    async def __aenter__(self):
        return self
    async def __aexit__(self, *args):
        pass
    async def with_transaction(self, callback, **options):
        assert options["write_concern"].document == {"w": "majority"}
        assert options["read_concern"].document == {"level": "snapshot"}
        async with self.db.lock:
            before = copy.deepcopy(self.db.docs)
            try:
                if self.db.fail_before:
                    raise RuntimeError("private database failure")
                result = await callback(self)
            except BaseException:
                self.db.docs = before
                raise
            if self.db.unknown_commit:
                raise RuntimeError("commit outcome unknown")
            return result


class FakeDB:
    def __init__(self):
        user, otp = records()
        self.docs = {"users": [user], "email_otps": [otp]}
        self.client = self
        self.lock = asyncio.Lock()
        self.user_update_fails = self.fail_before = self.unknown_commit = self.insert_fails = False
    def __getitem__(self, name):
        return FakeCollection(self, name)
    async def start_session(self):
        return FakeSession(self)


class FakeQueue:
    def __init__(self, failure=False):
        self.jobs, self.failure = [], failure
    def submit(self, **kwargs):
        if self.failure:
            raise RuntimeError("private mail failure")
        self.jobs.append(kwargs)


def service(db, queue=None):
    return SignupVerificationService(db, queue, secret=SecretStr(SECRET))


def test_success_single_use_token_session_and_welcome():
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        svc = service(db, queue)
        assert await svc.verify(email=EMAIL, otp="111111") is None
        token = await svc.verify(email=EMAIL, otp=OTP)
        claims = verify_access_token(token, secret=SECRET)
        user, record = db.docs["users"][0], db.docs["email_otps"][0]
        assert user["email_verified"] is True and "unverified_expires_at" not in user
        assert user["session_version"] == claims["session_version"] == 1
        assert user["session_phone_label"] == "My phone" and user["session_started_at"].tzinfo
        assert user["active_session_id"] == claims["session_id"]
        assert user["session_expires_at"].timestamp() == claims["exp"]
        assert claims["email"] == EMAIL and claims["role"] == "user"
        assert record["attempts"] == 2 and record["used_at"] is not None
        assert await svc.verify(email=EMAIL, otp=OTP) is None
        assert len(queue.jobs) == 1 and queue.jobs[0]["template"] == "signup_welcome"
        assert OTP not in repr(queue.jobs)
    run(scenario())


def test_fifth_attempt_can_succeed_but_sixth_is_rejected():
    async def scenario():
        db = FakeDB()
        svc = service(db)
        for _ in range(4):
            assert await svc.verify(email=EMAIL, otp="999999") is None
        assert await svc.verify(email=EMAIL, otp=OTP) is not None
        db = FakeDB()
        svc = service(db)
        for _ in range(5):
            assert await svc.verify(email=EMAIL, otp="999999") is None
        assert await svc.verify(email=EMAIL, otp=OTP) is None
        assert db.docs["email_otps"][0]["attempts"] == 5
        assert not db.docs["users"][0]["email_verified"]
    run(scenario())


@pytest.mark.parametrize("change", ["expired_otp", "expired_user", "used", "banned", "verified", "other_user", "other_purpose", "active_session"])
def test_rejects_invalid_state_without_consuming_attempt(change):
    async def scenario():
        db = FakeDB()
        user, otp = db.docs["users"][0], db.docs["email_otps"][0]
        if change == "expired_otp":
            otp["created_at"] = NOW - timedelta(minutes=20)
            otp["expires_at"] = NOW - timedelta(minutes=1)
        elif change == "expired_user":
            user["unverified_expires_at"] = NOW - timedelta(seconds=1)
        elif change == "used":
            otp["used_at"] = NOW
        elif change == "banned":
            user["is_banned"] = True
        elif change == "verified":
            user["email_verified"] = True
        elif change == "other_user":
            otp["user_id"] = str(ObjectId())
        elif change == "other_purpose":
            otp["purpose"] = "password_reset"
        else:
            user["active_session_id"] = str(uuid.uuid4())
        assert await service(db).verify(email=EMAIL, otp=OTP) is None
        assert otp["attempts"] == 0
    run(scenario())


def test_latest_locked_code_does_not_fall_back_to_older_code():
    async def scenario():
        db = FakeDB()
        old = db.docs["email_otps"][0]
        newer = copy.deepcopy(old)
        newer["_id"] = ObjectId()
        newer["created_at"] = old["created_at"] + timedelta(seconds=1)
        newer["attempts"] = 5
        db.docs["email_otps"].append(newer)
        assert await service(db).verify(email=EMAIL, otp=OTP) is None
        assert old["attempts"] == 0
    run(scenario())


def test_concurrent_success_only_one_token():
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        results = await asyncio.gather(*(service(db, queue).verify(email=EMAIL, otp=OTP) for _ in range(10)))
        assert sum(result is not None for result in results) == 1
        assert len(queue.jobs) == 1 and db.docs["email_otps"][0]["attempts"] == 1
    run(scenario())


def test_failed_user_update_rolls_back_consumption():
    async def scenario():
        db = FakeDB()
        db.user_update_fails = True
        assert await service(db).verify(email=EMAIL, otp=OTP) is None
        assert db.docs["email_otps"][0]["attempts"] == 0
        assert db.docs["email_otps"][0]["used_at"] is None
    run(scenario())


def test_unknown_commit_is_503_and_welcome_failure_does_not_undo_session():
    async def scenario():
        db = FakeDB()
        db.unknown_commit = True
        with pytest.raises(VerificationUnavailable) as error:
            await service(db).verify(email=EMAIL, otp=OTP)
        assert "unknown" not in str(error.value)
        assert db.docs["users"][0]["email_verified"]  # Commit may have succeeded; no token was returned.
        db = FakeDB()
        assert await service(db, FakeQueue(failure=True)).verify(email=EMAIL, otp=OTP)
        assert db.docs["users"][0]["email_verified"]
    run(scenario())


@pytest.mark.parametrize("otp", ["12345", "1234567", "１２３４５６", 123456, "12 456"])
def test_request_code_format(otp):
    with pytest.raises(ValidationError):
        SignupVerificationRequest(email=EMAIL, otp=otp)


def test_welcome_template_escapes_input():
    message = render_message(sender="sender@example.com", recipient=EMAIL, template="signup_welcome", values={"name": "<Asha>"})
    assert "<Asha>" in message.get_body(preferencelist=("plain",)).get_content()
    assert "&lt;Asha&gt;" in message.get_body(preferencelist=("html",)).get_content()


class Limiter:
    def __init__(self):
        self.allowed = True
        self.calls = []
    async def check(self, action, *, ip, email):
        self.calls.append((action, email))
        return Decision(self.allowed, 8)


class RouteService:
    def __init__(self):
        self.result, self.calls, self.failure = "private-token", [], False
    async def verify(self, *, email, otp, phone_label="My phone"):
        self.calls.append((email, otp))
        if self.failure:
            raise VerificationUnavailable("private failure")
        return self.result


def test_route_responses_rate_limit_and_no_cache():
    app = create_app(Settings(_env_file=None))
    limiter, svc = Limiter(), RouteService()
    app.state.rate_limiter, app.state.signup_verification = limiter, svc
    client = TestClient(app, client=("127.0.0.1", 1234))
    payload = {"email": "TEST@EXAMPLE.COM", "otp": OTP}
    result = client.post("/auth/signup/verify", json=payload)
    assert result.status_code == 200 and result.json() == {"access_token": "private-token", "token_type": "bearer", "expires_in": 3600}
    assert result.headers["cache-control"] == "no-store" and limiter.calls == [("otp_verify", EMAIL)]
    limiter.allowed = False
    result = client.post("/auth/signup/verify", json=payload)
    assert result.status_code == 429 and result.headers["Retry-After"] == "8" and len(svc.calls) == 1
    limiter.allowed, svc.result = True, None
    result = client.post("/auth/signup/verify", json=payload)
    assert result.status_code == 400 and result.json()["error"]["code"] == "INVALID_SIGNUP_OTP" and OTP not in result.text
    svc.failure = True
    result = client.post("/auth/signup/verify", json=payload)
    assert result.status_code == 503 and "private" not in result.text
    app.state.signup_verification = None
    assert client.post("/auth/signup/verify", json=payload).status_code == 503
    assert client.post("/auth/signup/verify", json={**payload, "otp": "bad"}).status_code == 422


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="MONGO_REPLICA_TEST_URI is not configured")
def test_live_replica_transaction_and_concurrency():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_verify_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await create_indexes(db)
            user, otp = records()
            await db.users.insert_one(user)
            await db.email_otps.insert_one(otp)
            queue = FakeQueue()
            svc = service(db, queue)
            assert await svc.verify(email=EMAIL, otp="999999") is None
            results = await asyncio.gather(*(svc.verify(email=EMAIL, otp=OTP) for _ in range(5)))
            assert sum(token is not None for token in results) == 1
            actual_user = await db.users.find_one({"_id": user["_id"]})
            actual_otp = await db.email_otps.find_one({"_id": otp["_id"]})
            assert actual_user["email_verified"] and "unverified_expires_at" not in actual_user
            assert actual_otp["attempts"] == 2 and actual_otp["used_at"] is not None and len(queue.jobs) == 1
            # Verify the returned first-session token against the actual replica.
            from app.core.active_session import ActiveSessionGuard
            token = next(token for token in results if token is not None)
            session = await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
            assert session.session_id == actual_user["active_session_id"]
            assert session.session_version == actual_user["session_version"]
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_concurrent_wrong_attempts_stop_at_five():
    async def scenario():
        db = FakeDB()
        svc = service(db)
        results = await asyncio.gather(*(svc.verify(email=EMAIL, otp="999999") for _ in range(12)))
        assert all(result is None for result in results)
        assert db.docs["email_otps"][0]["attempts"] == 5
        assert await svc.verify(email=EMAIL, otp=OTP) is None
    run(scenario())


def test_database_errors_and_bad_record_are_fail_closed():
    async def scenario():
        db = FakeDB()
        db.fail_before = True
        with pytest.raises(VerificationUnavailable) as error:
            await service(db).verify(email=EMAIL, otp=OTP)
        assert "private" not in str(error.value)
        assert db.docs["email_otps"][0]["attempts"] == 0
        db.fail_before = False
        db.docs["email_otps"][0]["otp_hash"] = "invalid"
        with pytest.raises(VerificationUnavailable):
            await service(db).verify(email=EMAIL, otp=OTP)
        assert not db.docs["users"][0]["email_verified"]
    run(scenario())


def test_lifespan_registers_verification_without_smtp(monkeypatch):
    class Mongo:
        def __init__(self, uri):
            self.db = None
        async def connect(self):
            self.db = FakeDB()
        def close(self):
            self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET,
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        assert isinstance(app.state.signup_verification, SignupVerificationService)
        assert app.state.signup_service is None and app.state.mail_queue is None
    assert app.state.signup_verification is None


def test_verification_stores_selected_friendly_label():
    async def scenario():
        db = FakeDB()
        assert await service(db).verify(email=EMAIL, otp=OTP, phone_label="Android tablet")
        user = db.docs["users"][0]
        assert user["session_phone_label"] == "Android tablet" and user["session_started_at"].tzinfo
    run(scenario())


@pytest.mark.parametrize("field", ["email", "email_verified", "is_banned", "active_session_id",
                                    "session_version", "signup_otp_generation", "unverified_expires_at"])
def test_verification_rejects_array_account_fields_without_consuming_otp(field):
    async def scenario():
        db = FakeDB()
        user = db.docs["users"][0]
        user[field] = [user[field]]
        before = copy.deepcopy(db.docs)
        assert await service(db).verify(email=EMAIL, otp=OTP) is None
        assert db.docs == before
    run(scenario())


def test_verification_fails_closed_on_null_generation():
    async def scenario():
        db = FakeDB(); db.docs["users"][0]["signup_otp_generation"] = None
        before = copy.deepcopy(db.docs)
        assert await service(db).verify(email=EMAIL, otp=OTP) is None
        assert db.docs == before
    run(scenario())
