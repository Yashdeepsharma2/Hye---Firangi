"""Active session dependency and revocation tests; replica-set test is opt-in."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from bson import Int64, ObjectId
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.write_concern import WriteConcern
from pydantic import SecretStr

from app.config import Settings
from app.core.active_session import ActiveSessionGuard, SessionCheckUnavailable, SessionRevoked
from app.core.security import InvalidAccessToken, create_access_token, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.user import User
from app.services.session_transfer import SessionTransferService
from test_login import EMAIL, SECRET, user_record
from test_session_transfer import CODE, active_db, snapshot
from test_signup_verification import FakeQueue, run


def active_record():
    return user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                       session_expires_at=datetime.now(timezone.utc) + timedelta(hours=1))


def token_for(doc, *, role="user", secret=SECRET, **overrides):
    args = {"email": doc["email"], "role": role, "session_id": doc["active_session_id"],
            "session_version": doc["session_version"], "secret": secret}
    args.update(overrides)
    return create_access_token(**args)


class GuardUsers:
    def __init__(self, records):
        self._records = records
        self.calls, self.options = [], None
        self.read_options = None
        self.failure = False
    def with_options(self, **kwargs):
        self.options = kwargs
        if "read_concern" in kwargs:
            self.read_options = kwargs
        return self
    async def find_one(self, query, projection, *, max_time_ms, hint):
        assert hint == "users_email_unique"
        self.calls.append((copy.deepcopy(query), projection, max_time_ms))
        if self.failure:
            raise RuntimeError("private-database-uri-secret")
        for doc in self._records():
            expiry = doc.get("session_expires_at")
            if (doc.get("email") == query["email"] and isinstance(expiry, datetime)
                    and expiry.utcoffset() is not None and expiry > datetime.now(timezone.utc)):
                return {key: copy.deepcopy(doc[key]) for key, enabled in projection.items() if enabled and key in doc}
        return None
    async def find_one_and_update(self, query, update, *, return_document, maxTimeMS, collation):
        assert collation.document == {"locale": "simple"}
        from test_owner_login import matches
        if self.failure:
            raise RuntimeError("private-database-uri-secret")
        for doc in self._records():
            if matches(doc, query):
                doc["session_last_activity_at"] = datetime.now(timezone.utc)
                return copy.deepcopy(doc)
        return None


class GuardDB:
    def __init__(self, records):
        self.users = GuardUsers(records if callable(records) else lambda: records)
    def __getitem__(self, name):
        assert name == "users"
        return self.users


def guard(db):
    return ActiveSessionGuard(db, secret=SecretStr(SECRET))


def test_valid_session_uses_fresh_linearizable_primary_read_and_private_principal():
    async def scenario():
        doc = active_record()
        db = GuardDB([doc])
        service = guard(db)
        token = token_for(doc)
        principal = await service.validate(token)
        assert principal.user_id == doc["_id"] and principal.session_id == doc["active_session_id"]
        assert EMAIL not in repr(principal) and doc["active_session_id"] not in repr(principal)
        assert db.users.read_options["read_concern"].document == {"level": "linearizable"}
        assert db.users.read_options["read_preference"].name == "Primary"
        query, projection, timeout = db.users.calls[0]
        assert query["email"] == EMAIL and "$$NOW" in str(query) and timeout == 2000
        assert "password_hash" not in projection and "mobile" not in projection
        doc["session_version"] += 1
        with pytest.raises(SessionRevoked):
            await service.validate(token)
        assert len(db.users.calls) == 2  # No cross-request authorization cache.
    run(scenario())


@pytest.mark.parametrize("change", ["removed", "unverified", "banned", "session_id", "version", "expired", "none_expiry"])
def test_state_mismatch_revokes_valid_token(change):
    async def scenario():
        doc = active_record()
        db = GuardDB([doc])
        token = token_for(doc)
        if change == "removed":
            db.users = GuardUsers(lambda: [])
        elif change == "unverified":
            doc["email_verified"] = False
        elif change == "banned":
            doc["is_banned"] = True
        elif change == "session_id":
            doc["active_session_id"] = str(uuid.uuid4())
        elif change == "version":
            doc["session_version"] += 1
        elif change == "expired":
            doc["session_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        else:
            doc["session_expires_at"] = None
        with pytest.raises(SessionRevoked):
            await guard(db).validate(token)
    run(scenario())


@pytest.mark.parametrize("field,value", [
    ("email_verified", 1), ("is_banned", 0), ("active_session_id", ["not-a-session"]),
    ("session_version", True), ("session_version", [3]), ("email", [EMAIL]),
])
def test_malformed_document_cannot_satisfy_guard(field, value):
    async def scenario():
        doc = active_record()
        token = token_for(doc)
        doc[field] = value
        with pytest.raises(SessionRevoked):
            await guard(GuardDB([doc])).validate(token)
    run(scenario())


def test_malformed_document_id_and_database_failure_fail_closed():
    async def scenario():
        doc = active_record()
        token = token_for(doc)
        doc["_id"] = "not-a-mongo-object-id"
        db = GuardDB([doc])
        with pytest.raises(SessionCheckUnavailable):
            await guard(db).validate(token)
        db.users.failure = True
        with pytest.raises(SessionCheckUnavailable) as error:
            await guard(db).validate(token)
        assert "private" not in str(error.value)
    run(scenario())


def test_invalid_expired_and_owner_tokens_are_rejected_before_database():
    async def scenario():
        doc = active_record()
        db = GuardDB([doc])
        svc = guard(db)
        valid = token_for(doc)
        header, payload, signature = valid.split(".")
        tampered = f"{header}.{payload}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"
        claims = jwt.decode(valid, options={"verify_signature": False})
        expired = jwt.encode({**claims, "exp": 1}, SECRET, algorithm="HS256")
        wrong_aud = jwt.encode({**claims, "aud": "other"}, SECRET, algorithm="HS256")
        for invalid in ("not-a-token", tampered, expired, wrong_aud, token_for(doc, role="owner")):
            with pytest.raises(InvalidAccessToken):
                await svc.validate(invalid)
        assert not db.users.calls
    run(scenario())


def test_token_rechecked_after_database_read(monkeypatch):
    import app.core.active_session as module
    original = module.verify_access_token
    calls = []
    def expires_during_read(token, *, secret):
        calls.append(token)
        if len(calls) == 2:
            raise InvalidAccessToken("expired")
        return original(token, secret=secret)
    monkeypatch.setattr(module, "verify_access_token", expires_during_read)
    async def scenario():
        doc = active_record()
        with pytest.raises(InvalidAccessToken):
            await guard(GuardDB([doc])).validate(token_for(doc))
        assert len(calls) == 2
    run(scenario())


def test_status_route_handles_bearer_headers_and_redacts_errors(capsys):
    doc = active_record()
    token = token_for(doc)
    db = GuardDB([doc])
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard = guard(db)
    client = TestClient(app, client=("127.0.0.1", 1234))
    result = client.get("/auth/session", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 200 and result.json() == {"active": True}
    assert result.headers["cache-control"] == "no-store" and token not in result.text and EMAIL not in result.text
    assert client.get("/auth/session", headers={"Authorization": "bearer " + token}).status_code == 200
    for headers in ({}, {"Authorization": "Basic " + token}, {"Authorization": "Bearer  " + token},
                    {"Authorization": "Bearer invalid"}, {"Authorization": "Bearer " + "x" * 8193},
                    [("Authorization", "Bearer " + token), ("Authorization", "Bearer " + token)]):
        response = client.get("/auth/session", headers=headers)
        assert response.status_code == 401 and response.json()["error"]["code"] == "INVALID_ACCESS_TOKEN"
        assert response.headers["www-authenticate"] == "Bearer"
        assert token not in response.text and EMAIL not in response.text
    doc["is_banned"] = True
    response = client.get("/auth/session", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 401 and response.json()["error"]["code"] == "SESSION_REVOKED"
    assert token not in response.text and doc["active_session_id"] not in response.text
    db.users.failure = True
    response = client.get("/auth/session", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 503 and response.json()["error"]["code"] == "SESSION_CHECK_UNAVAILABLE"
    assert "private" not in response.text
    app.state.active_session_guard = None
    assert client.get("/auth/session", headers={"Authorization": "Bearer " + token}).status_code == 503
    logs = capsys.readouterr().err
    assert token not in logs and EMAIL not in logs and doc["active_session_id"] not in logs


def test_transfer_makes_old_token_fail_guard_and_new_token_pass(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        old_user = snapshot(db)
        old_token = token_for(db.docs["users"][0])
        svc = guard(GuardDB(lambda: db.docs["users"]))
        assert (await svc.validate(old_token)).session_version == 3
        transfer = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await transfer.start(old_user)
        new_token = await transfer.confirm(snapshot(db), otp=CODE, phone_label="Android phone")
        assert verify_access_token(old_token, secret=SECRET)["session_version"] == 3  # Signature alone still valid.
        with pytest.raises(SessionRevoked):
            await svc.validate(old_token)
        assert (await svc.validate(new_token)).session_version == 4
    run(scenario())


def test_lifespan_registers_guard_only_with_secret(monkeypatch):
    class Mongo:
        def __init__(self, uri):
            self.db = None
        async def connect(self):
            self.db = GuardDB([])
        def close(self):
            self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET,
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        assert isinstance(app.state.active_session_guard, ActiveSessionGuard)
    assert app.state.active_session_guard is None
    app = create_app(Settings(_env_file=None, app_signing_secret="",
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app) as client:
        assert app.state.active_session_guard is None
        assert client.get("/auth/session", headers={"Authorization": "Bearer anything"}).status_code == 503


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="MONGO_REPLICA_TEST_URI is not configured")
def test_live_replica_transfer_then_linearizable_session_check(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_guard_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await create_indexes(db)
            original = active_db().docs["users"][0]
            await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(original)
            old = token_for(original)
            svc = guard(db)
            assert (await svc.validate(old)).session_version == 3
            transfer = SessionTransferService(db, FakeQueue(), secret=SecretStr(SECRET))
            await transfer.start(User.model_validate(original))
            fresh = User.model_validate(await db.users.find_one({"_id": original["_id"]}))
            new = await transfer.confirm(fresh, otp=CODE, phone_label="My phone")
            with pytest.raises(SessionRevoked):
                await svc.validate(old)
            assert (await svc.validate(new)).session_version == 4
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_boolean_version_and_array_matching_session_id_are_rejected():
    async def scenario():
        doc = active_record()
        doc["session_version"] = 1
        token = token_for(doc)
        doc["session_version"] = True
        with pytest.raises(SessionRevoked):
            await guard(GuardDB([doc])).validate(token)
        doc["session_version"] = Int64(1)
        assert (await guard(GuardDB([doc])).validate(token)).session_version == 1
        doc["active_session_id"] = [doc["active_session_id"]]
        with pytest.raises(SessionRevoked):
            await guard(GuardDB([doc])).validate(token)
    run(scenario())


def test_openapi_documents_bearer_security():
    app = create_app(Settings(_env_file=None))
    schema = app.openapi()
    assert schema["paths"]["/auth/session"]["get"]["security"] == [{"HTTPBearer": []}]


def test_hanging_database_read_times_out_and_fails_closed(monkeypatch):
    import app.core.active_session as module
    monkeypatch.setattr(module, "_READ_TIMEOUT_SECONDS", 0.01)
    async def scenario():
        doc = active_record()
        db = GuardDB([doc])
        cancelled = asyncio.Event()
        async def hanging(*args, **kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        db.users.find_one = hanging
        with pytest.raises(SessionCheckUnavailable):
            await guard(db).validate(token_for(doc))
        assert cancelled.is_set()
    run(scenario())
