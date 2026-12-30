"""Owner login and 2FA tests. Live replica-set coverage requires an isolated deployment."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from bson import Int64
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr

from app.config import Settings
from app.core.active_session import InvalidAccessToken
from app.core.security import hash_password, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.owner import Owner
from app.services.owner_login import InvalidOwnerCredentials, OwnerLoginService, OwnerLoginUnavailable
from test_active_session import GuardDB, guard
from test_login import EMAIL, PASSWORD, SECRET, HASH
from test_session_transfer import FakeLimiter
from test_signup_verification import FakeDB as TransactionDB, FakeQueue, FakeSession, run

CODE = "012345"


def owner_record(twofa=False, legacy=False):
    doc = Owner(email=EMAIL, password_hash=HASH, alert_email="alerts@example.com", is_owner=True,
                unlimited_quota=True, email_2fa_enabled=twofa).to_mongo()
    if legacy:
        for field in ("email_2fa_enabled", "session_version", "active_session_id", "session_expires_at",
                      "owner_otp_generation", "owner_otp_sent_at"):
            doc.pop(field)
    return doc


def expression(doc, value):
    if isinstance(value, str):
        if value == "$$NOW": return datetime.now(timezone.utc)
        if value.startswith("$"): return doc.get(value[1:])
        return value
    if not isinstance(value, dict): return value
    if "$and" in value: return all(expression(doc, x) for x in value["$and"])
    if "$or" in value: return any(expression(doc, x) for x in value["$or"])
    if "$type" in value:
        key = value["$type"][1:]
        if key not in doc: return "missing"
        obj = doc[key]
        if type(obj) is bool: return "bool"
        if isinstance(obj, Int64): return "long"
        if type(obj) is int: return "int"
        if type(obj) is str: return "string"
        if obj is None: return "null"
        if isinstance(obj, datetime): return "date"
        return "array" if isinstance(obj, list) else "other"
    if "$eq" in value:
        a, b = value["$eq"]
        return expression(doc, a) == expression(doc, b)
    if "$in" in value:
        a, b = value["$in"]
        return expression(doc, a) in b
    if any(k in value for k in ("$gt", "$lte", "$lt")):
        op = next(k for k in ("$gt", "$lte", "$lt") if k in value)
        a, b = (expression(doc, x) for x in value[op])
        if a is None or b is None: return False
        try: return a > b if op == "$gt" else a <= b if op == "$lte" else a < b
        except TypeError: return False
    if "$ifNull" in value:
        a, b = value["$ifNull"]
        a = expression(doc, a)
        return a if a is not None else expression(doc, b)
    if "$subtract" in value:
        a, b = value["$subtract"]
        return expression(doc, a) - timedelta(milliseconds=expression(doc, b))
    raise AssertionError(value)


def matches(doc, query):
    for key, value in query.items():
        if key == "$expr":
            if not expression(doc, value): return False
        elif isinstance(value, dict) and "$in" in value:
            if doc.get(key) not in value["$in"]: return False
        elif doc.get(key) != value: return False
    return True


class Collection:
    def __init__(self, db, name): self.db, self.name = db, name
    def with_options(self, **kwargs):
        self.db.options.append(kwargs)
        return self
    async def find_one(self, query, *, session=None):
        return next((copy.deepcopy(x) for x in self.db.docs[self.name] if matches(x, query)), None)
    def find(self, query, projection, *, session):
        entries = [{"otp_hash": doc.get("otp_hash")} for doc in self.db.docs[self.name] if matches(doc, query)]
        class Cursor:
            def limit(self, number): self.maximum = number; return self
            async def to_list(self, length): return copy.deepcopy(entries[:min(self.maximum, length)])
        return Cursor()
    async def find_one_and_update(self, query, update, *, return_document, session=None):
        if self.db.before_owner_update and self.name == "owner_config":
            self.db.before_owner_update(self.db.docs[self.name][0])
            self.db.before_owner_update = None
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                self._apply(doc, update)
                return copy.deepcopy(doc)
        return None
    async def insert_one(self, document, *, session):
        if self.db.insert_fails: raise RuntimeError("private")
        self.db.docs[self.name].append(copy.deepcopy(document))
    async def update_one(self, query, update, *, session):
        if self.name == "owner_config" and self.db.user_update_fails:
            return SimpleNamespace(matched_count=0)
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                self._apply(doc, update)
                return SimpleNamespace(matched_count=1)
        return SimpleNamespace(matched_count=0)
    @staticmethod
    def _apply(doc, update):
        doc.update(update.get("$set", {}))
        for k, v in update.get("$inc", {}).items(): doc[k] = doc.get(k, 0) + v
        for k in update.get("$currentDate", {}): doc[k] = datetime.now(timezone.utc)


class FakeDB(TransactionDB):
    def __init__(self, twofa=False, legacy=False):
        super().__init__()
        self.docs = {"owner_config": [owner_record(twofa, legacy)], "email_otps": []}
        self.options, self.before_owner_update = [], None
    def __getitem__(self, name): return Collection(self, name)
    async def start_session(self): return FakeSession(self)


def make_service(db, queue=None): return OwnerLoginService(db, queue, secret=SecretStr(SECRET))


def test_password_login_legacy_owner_and_role_separation():
    async def scenario():
        db = FakeDB(legacy=True)
        svc = make_service(db)
        owner = await svc.authenticate(EMAIL, PASSWORD)
        token = await svc.login(owner)
        claims = verify_access_token(token, secret=SECRET)
        assert claims["role"] == "owner" and claims["session_version"] == 1
        assert claims["exp"] - claims["iat"] == 900
        assert db.docs["owner_config"][0]["active_session_id"] == claims["session_id"]
        assert db.options[0]["read_concern"].document == {"level": "majority"}
        assert db.options[0]["write_concern"].document == {"w": "majority"}
        with pytest.raises(InvalidAccessToken): await guard(GuardDB([])).validate(token)
        with pytest.raises(InvalidOwnerCredentials): await svc.authenticate(EMAIL, "incorrect")
        with pytest.raises(InvalidOwnerCredentials): await svc.authenticate("other@example.com", PASSWORD)
        await svc.close()
    run(scenario())


def test_stale_password_and_2fa_state_cannot_issue_token():
    async def scenario():
        for change in ("password", "2fa", "version", "generation", "is_owner"):
            db = FakeDB()
            svc = make_service(db)
            old = await svc.authenticate(EMAIL, PASSWORD)
            def mutate(doc):
                if change == "password": doc["password_hash"] = hash_password("different password")
                if change == "2fa": doc["email_2fa_enabled"] = True
                if change == "version": doc["session_version"] = 1
                if change == "generation": doc["owner_otp_generation"] = 1
                if change == "is_owner": doc["is_owner"] = False
            db.before_owner_update = mutate
            with pytest.raises(OwnerLoginUnavailable): await svc.login(old)
            assert db.docs["owner_config"][0].get("active_session_id") is None
            await svc.close()
    run(scenario())


def test_2fa_confirmation_single_use_and_attempts(monkeypatch):
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = FakeDB(twofa=True), FakeQueue()
        svc = make_service(db, queue)
        assert await svc.login(await svc.authenticate(EMAIL, PASSWORD)) is None
        assert queue.jobs[0]["recipient"] == EMAIL and queue.jobs[0]["template"] == "owner_2fa_otp"
        raw = db.docs["email_otps"][0]
        assert CODE not in repr(raw) and raw["owner_session_version"] == 0
        assert HASH not in repr(raw) and raw["owner_credential_binding"] != HASH
        owner = await svc.authenticate(EMAIL, PASSWORD)
        for _ in range(4): assert await svc.confirm(owner, "999999") is None
        token = await svc.confirm(owner, CODE)
        assert verify_access_token(token, secret=SECRET)["role"] == "owner"
        assert raw["attempts"] == 5 and raw["used_at"] is not None
        assert await svc.confirm(owner, CODE) is None
        assert await svc.confirm(await svc.authenticate(EMAIL, PASSWORD), CODE) is None
        await svc.close()
    run(scenario())


def test_locked_expired_resend_and_collision(monkeypatch):
    values = iter([CODE, CODE, "654321"])
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: next(values))
    async def scenario():
        db, queue = FakeDB(twofa=True), FakeQueue()
        svc = make_service(db, queue)
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        assert len(queue.jobs) == 1
        owner = await svc.authenticate(EMAIL, PASSWORD)
        for _ in range(5): assert await svc.confirm(owner, "999999") is None
        assert await svc.confirm(owner, CODE) is None
        db.docs["owner_config"][0]["owner_otp_sent_at"] -= timedelta(seconds=61)
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        assert queue.jobs[-1]["values"]["otp"] == "654321"
        owner = await svc.authenticate(EMAIL, PASSWORD)
        assert await svc.confirm(owner, CODE) is None
        raw = db.docs["email_otps"][-1]
        raw["created_at"] -= timedelta(minutes=11)
        raw["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        assert await svc.confirm(owner, "654321") is None
        db.docs["email_otps"].pop()
        assert await svc.confirm(owner, CODE) is None
        await svc.close()
    run(scenario())


@pytest.mark.parametrize("change", ["password", "session", "disabled", "generation", "purpose", "binding"])
def test_changed_owner_state_invalidates_code(change, monkeypatch):
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = FakeDB(twofa=True), FakeQueue()
        svc = make_service(db, queue)
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        user = db.docs["owner_config"][0]
        record = db.docs["email_otps"][0]
        if change == "password": user["password_hash"] = hash_password("different password")
        if change == "session": user["session_version"] = 1
        if change == "disabled": user["email_2fa_enabled"] = False
        if change == "generation": user["owner_otp_generation"] += 1
        if change == "purpose": record["purpose"] = "signup"
        if change == "binding": record["owner_credential_binding"] = "0" * 64
        password = "different password" if change == "password" else PASSWORD
        assert await svc.confirm(await svc.authenticate(EMAIL, password), CODE) is None
        assert user.get("active_session_id") is None
        await svc.close()
    run(scenario())


def test_rollback_unknown_outcome_queue_failure_and_concurrent(monkeypatch):
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = FakeDB(twofa=True), FakeQueue()
        svc = make_service(db, queue)
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        owner = await svc.authenticate(EMAIL, PASSWORD)
        db.user_update_fails = True
        assert await svc.confirm(owner, CODE) is None
        assert db.docs["email_otps"][0]["attempts"] == 0
        db.user_update_fails = False
        values = await asyncio.gather(*(svc.confirm(owner, CODE) for _ in range(5)))
        assert sum(token is not None for token in values) == 1
        await svc.close()
        db, queue = FakeDB(twofa=True), FakeQueue()
        svc = make_service(db, queue)
        await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        owner = await svc.authenticate(EMAIL, PASSWORD)
        db.unknown_commit = True
        with pytest.raises(OwnerLoginUnavailable): await svc.confirm(owner, CODE)
        assert db.docs["owner_config"][0]["session_version"] == 1
        await svc.close()
        db, queue = FakeDB(twofa=True), FakeQueue(failure=True)
        svc = make_service(db, queue)
        with pytest.raises(OwnerLoginUnavailable): await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        assert len(db.docs["email_otps"]) == 1
        await svc.close()
    run(scenario())


def test_http_status_limit_and_secret_redaction():
    from app.services.owner_login import InvalidOwnerCredentials
    app = create_app(Settings(_env_file=None))
    app.state.rate_limiter = FakeLimiter()
    class FakeService:
        async def authenticate(self, email, password):
            if password != PASSWORD: raise InvalidOwnerCredentials()
            return SimpleNamespace(email_2fa_enabled=True)
        async def login(self, owner): return None
        async def confirm(self, owner, otp): return "example-token" if otp == CODE else None
    app.state.owner_login = FakeService()
    client = TestClient(app, client=("127.0.0.1", 1111))
    data = {"email": EMAIL, "password": PASSWORD}
    r = client.post("/auth/owner/login", json=data)
    assert r.status_code == 202 and r.json() == {"verification_required": True}
    assert r.headers["cache-control"] == "no-store" and PASSWORD not in r.text
    r = client.post("/auth/owner/login/confirm", json={**data, "otp": CODE})
    assert r.status_code == 200 and r.json()["access_token"] == "example-token"
    r = client.post("/auth/owner/login/confirm", json={**data, "otp": "999999"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_OWNER_OTP"
    r = client.post("/auth/owner/login", json={**data, "password": "wrong"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert app.state.rate_limiter.calls == ["owner_login", "otp_send", "owner_login", "otp_verify",
                                             "owner_login", "otp_verify", "owner_login"]


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
def test_live_replica_set_owner_2fa(monkeypatch):
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=5000)
        db = client["firangi_owner_test_" + uuid.uuid4().hex]
        try:
            await create_indexes(db)
            await db.owner_config.insert_one(owner_record(legacy=True))
            queue = FakeQueue()
            svc = make_service(db, queue)
            first = await svc.login(await svc.authenticate(EMAIL, PASSWORD))
            assert verify_access_token(first, secret=SECRET)["role"] == "owner"
            await db.owner_config.update_one({"_id": "primary"}, {"$set": {"email_2fa_enabled": True}})
            assert await svc.login(await svc.authenticate(EMAIL, PASSWORD)) is None
            token = await svc.confirm(await svc.authenticate(EMAIL, PASSWORD), CODE)
            assert verify_access_token(token, secret=SECRET)["role"] == "owner"
            assert await svc.confirm(await svc.authenticate(EMAIL, PASSWORD), CODE) is None
            await svc.close()
        finally:
            await client.drop_database(db.name)
            client.close()
    run(scenario())


@pytest.mark.parametrize("field,bad", [("email_2fa_enabled", 1), ("session_version", True),
                                      ("owner_otp_generation", -1), ("is_owner", False)])
def test_corrupt_owner_fails_closed(field, bad):
    async def scenario():
        db, queue = FakeDB(twofa=True), FakeQueue()
        db.docs["owner_config"][0][field] = bad
        svc = make_service(db, queue)
        with pytest.raises(OwnerLoginUnavailable): await svc.authenticate(EMAIL, PASSWORD)
        assert not queue.jobs
        await svc.close()
    run(scenario())


def test_email_2fa_never_falls_back_without_queue(monkeypatch):
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        db = FakeDB(twofa=True)
        svc = make_service(db)
        with pytest.raises(OwnerLoginUnavailable): await svc.login(await svc.authenticate(EMAIL, PASSWORD))
        assert db.docs["owner_config"][0]["active_session_id"] is None
        assert not db.docs["email_otps"]
        await svc.close()
    run(scenario())


def test_http_password_only_and_rate_limiting():
    app = create_app(Settings(_env_file=None))
    limiter = FakeLimiter()
    app.state.rate_limiter = limiter
    class FakeService:
        async def authenticate(self, email, password): return SimpleNamespace(email_2fa_enabled=False)
        async def login(self, owner): return "owner-token"
    app.state.owner_login = FakeService()
    client = TestClient(app, client=("127.0.0.1", 1111))
    result = client.post("/auth/owner/login", json={"email": EMAIL, "password": PASSWORD})
    assert result.status_code == 200 and result.json()["access_token"] == "owner-token"
    assert result.headers["cache-control"] == "no-store"
    limiter.deny = "owner_login"
    result = client.post("/auth/owner/login", json={"email": EMAIL, "password": PASSWORD})
    assert result.status_code == 429 and result.headers["retry-after"] == "9"


def test_seed_2fa_option_is_initial_only():
    from app.db.seed import SeedSettings, seed_database
    from test_seed import FakeDatabase
    async def scenario():
        db = FakeDatabase()
        config = SeedSettings(_env_file=None, owner_email=EMAIL, owner_initial_password=PASSWORD,
                              owner_email_2fa_enabled=True)
        await seed_database(db, config)
        owner = await db["owner_config"].find_one({"_id": "primary"})
        assert owner["email_2fa_enabled"] is True
        config = SeedSettings(_env_file=None, owner_email=EMAIL, owner_email_2fa_enabled=False)
        await seed_database(db, config)
        assert (await db["owner_config"].find_one({"_id": "primary"}))["email_2fa_enabled"] is True
    run(scenario())


def test_lifecycle_initializes_and_closes_owner_service_without_mail(monkeypatch):
    class Mongo:
        def __init__(self, uri): self.db = None
        async def connect(self): self.db = FakeDB()
        def close(self): self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET, brevo_smtp_user="",
                              brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        service = app.state.owner_login
        assert isinstance(service, OwnerLoginService) and app.state.mail_queue is None
    assert app.state.owner_login is None and service._workers._closed


def test_owner_2fa_template_renders_without_header_injection():
    from app.services.brevo_smtp import render_message
    msg = render_message(sender="sender@example.com", recipient=EMAIL, template="owner_2fa_otp",
                         values={"name": "Owner", "otp": CODE, "expires_minutes": 10})
    assert msg["Subject"] == "Firangi owner login verification"
    assert CODE in msg.get_body(preferencelist=("plain",)).get_content()
    with pytest.raises(ValueError):
        render_message(sender="sender@example.com", recipient=EMAIL, template="owner_2fa_otp",
                       values={"name": "Owner\nBcc: attacker@example.com", "otp": CODE, "expires_minutes": 10})
