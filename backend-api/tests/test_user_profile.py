"""Profile authorization and privacy checks; live replica test remains optional."""
import asyncio
import copy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern

from app.config import Settings
from app.core.active_session import ActiveSession, ActiveSessionGuard, SessionRevoked, require_active_session
from app.core.security import InvalidAccessToken
from app.db.mongo import create_indexes
from app.main import create_app
from app.services.user_profile import ProfileUnavailable, UserProfileService
from app.routes.auth import UserProfileResponse
from test_active_session import GuardDB, active_record, token_for
from test_login import SECRET
from test_owner_login import matches
from test_session_cleanup_guards import owner_doc, owner_token
from test_session_transfer import FakeLimiter
from test_signup_verification import run


def principal(doc):
    return ActiveSession(user_id=doc["_id"], email=doc["email"], session_id=doc["active_session_id"],
                         session_version=doc["session_version"], session_expires_at=doc["session_expires_at"],
                         token_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10))


class FakeCollection:
    def __init__(self, records):
        self.records, self.options, self.calls = records, [], []
        self.failure = None
        self.before_read = None
    def with_options(self, **options):
        self.options.append(options)
        return self
    async def find_one(self, query, projection, *, hint, max_time_ms, collation):
        assert collation.document == {"locale": "simple"}
        self.calls.append((copy.deepcopy(query), projection, hint, max_time_ms))
        if self.before_read:
            result = self.before_read()
            if asyncio.iscoroutine(result):
                await result
        if self.failure:
            raise self.failure
        doc = next((d for d in self.records if matches(d, query)), None)
        return None if doc is None else {k: copy.deepcopy(doc[k]) for k, v in projection.items() if v and k in doc}


class FakeDB:
    def __init__(self, records): self.users = FakeCollection(records)
    def __getitem__(self, name):
        assert name == "users"
        return self.users


def test_minimal_projection_primary_linearizable_and_no_repr_leaks():
    async def scenario():
        doc = active_record(); db = FakeDB([doc]); user = principal(doc)
        result = await UserProfileService(db).read(user)
        assert result == {"name": "Asha", "email": doc["email"], "language_pref": "en"}
        rendered = repr(UserProfileResponse(**result))
        assert "Asha" not in rendered and doc["email"] not in rendered
        query, projection, hint, max_time_ms = db.users.calls[0]
        assert query["_id"] == doc["_id"] and query["session_version"] == user.session_version
        assert "$$NOW" in str(query) and hint == "_id_" and max_time_ms == 2000
        assert projection == {"_id": 0, "name": 1, "email": 1, "language_pref": 1}
        assert db.users.options[0]["read_concern"].level == "linearizable"
        assert db.users.options[0]["read_preference"].name == "Primary"
    run(scenario())


@pytest.mark.parametrize("field,value", [
    ("email_verified", False), ("email_verified", 1), ("is_banned", True), ("is_banned", 0),
    ("active_session_id", "another"), ("active_session_id", ["another"]), ("session_version", 9),
    ("session_version", True), ("email", ["someone@example.com"]), ("session_expires_at", None),
    ("session_last_activity_at", None),
])
def test_revoked_or_malformed_session_state_cannot_read_profile(field, value):
    async def scenario():
        doc = active_record(); user = principal(doc)
        doc[field] = value
        with pytest.raises(SessionRevoked): await UserProfileService(FakeDB([doc])).read(user)
    run(scenario())


@pytest.mark.parametrize("field,value", [("name", ""), ("name", "x" * 101), ("name", "a\nb"),
                                          ("name", ["A"]), ("language_pref", "en\nprivate"),
                                          ("language_pref", None), ("email", "other@example.com")])
def test_bad_or_changed_profile_data_fails_closed(field, value):
    async def scenario():
        doc = active_record(); user = principal(doc); db = FakeDB([doc])
        # Simulate malformed projected data without changing the current-session match.
        original = db.users.find_one
        async def bad(*args, **kwargs):
            result = await original(*args, **kwargs)
            result[field] = value
            return result
        db.users.find_one = bad
        with pytest.raises(ProfileUnavailable): await UserProfileService(db).read(user)
    run(scenario())


def test_expired_identity_db_failures_and_timeout_are_safe(monkeypatch):
    import app.services.user_profile as module
    async def scenario():
        doc = active_record(); user = principal(doc); db = FakeDB([doc]); svc = UserProfileService(db)
        with pytest.raises(InvalidAccessToken): await svc.read(replace(user, token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        assert not db.users.calls
        db.users.failure = RuntimeError("private database uri or account")
        with pytest.raises(ProfileUnavailable) as error: await svc.read(user)
        assert "private" not in str(error.value)
        db.users.failure = None
        async def slow(): await asyncio.Event().wait()
        db.users.before_read = slow
        monkeypatch.setattr(module, "_READ_TIMEOUT_SECONDS", 0.01)
        with pytest.raises(ProfileUnavailable): await svc.read(user)
        assert len(db.users.calls) == 2
    run(scenario())


def test_token_expiring_during_read_never_returns_profile():
    async def scenario():
        doc = active_record(); db = FakeDB([doc]); user = replace(principal(doc), token_expires_at=datetime.now(timezone.utc) + timedelta(milliseconds=200))
        original = db.users.find_one
        async def delayed(*args, **kwargs):
            result = await original(*args, **kwargs)
            await asyncio.sleep(0.3)
            return result
        db.users.find_one = delayed
        with pytest.raises(InvalidAccessToken): await UserProfileService(db).read(user)
        assert len(db.users.calls) == 1
    run(scenario())


def test_http_auth_role_rate_limit_redaction_and_recheck():
    doc = active_record(); user = principal(doc); db = FakeDB([doc]); app = create_app(Settings(_env_file=None))
    app.dependency_overrides[require_active_session] = lambda: user
    limiter = FakeLimiter(); app.state.rate_limiter = limiter
    app.state.user_profile_service = UserProfileService(db)
    client = TestClient(app, client=("127.0.0.1", 1))
    response = client.get("/auth/profile")
    assert response.status_code == 200 and response.json() == {"name": "Asha", "email": user.email, "language_pref": "en"}
    assert response.headers["cache-control"] == "no-store" and limiter.calls == ["profile"]
    assert doc["mobile"] not in response.text and "password_hash" not in response.text and user.session_id not in response.text
    limiter.deny = "profile"
    assert client.get("/auth/profile").status_code == 429 and len(db.users.calls) == 1
    limiter.deny = None
    doc["session_version"] += 1
    revoked = client.get("/auth/profile")
    assert revoked.status_code == 401 and revoked.json()["error"]["code"] == "SESSION_REVOKED"
    assert revoked.headers["www-authenticate"] == "Bearer" and user.email not in revoked.text
    app.state.rate_limiter = None
    assert client.get("/auth/profile").status_code == 503
    app.dependency_overrides.clear()
    app.state.active_session_guard = ActiveSessionGuard(GuardDB([]), secret=SecretStr(SECRET))
    assert client.get("/auth/profile").status_code == 401
    assert client.get("/auth/profile", headers={"Authorization": f"Bearer {owner_token(owner_doc())}"}).status_code == 401


def test_real_guard_and_profile_route_recheck_session_after_authorization():
    doc = active_record()
    auth_users = GuardDB([doc]).users
    profile_users = FakeDB([doc]).users
    class Combined:
        def __getitem__(self, name):
            assert name == "users"
            return self
        def with_options(self, **kwargs):
            return self
        async def find_one(self, query, projection, *, hint, max_time_ms, collation=None):
            if hint == "users_email_unique":
                return await auth_users.find_one(query, projection, hint=hint, max_time_ms=max_time_ms)
            return await profile_users.find_one(query, projection, hint=hint, max_time_ms=max_time_ms, collation=collation)
        async def find_one_and_update(self, *args, **kwargs):
            return await auth_users.find_one_and_update(*args, **kwargs)
    db = Combined()
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
    app.state.user_profile_service = UserProfileService(db)
    app.state.rate_limiter = FakeLimiter()
    client = TestClient(app, client=("127.0.0.1", 1))
    headers = {"Authorization": f"Bearer {token_for(doc)}"}
    assert client.get("/auth/profile", headers=headers).status_code == 200
    profile_users.before_read = lambda: doc.update(session_version=doc["session_version"] + 1)
    response = client.get("/auth/profile", headers=headers)
    assert response.status_code == 401 and response.json()["error"]["code"] == "SESSION_REVOKED"
    assert doc["email"] not in response.text and "Asha" not in response.text


def test_application_lifespan_registers_and_clears_profile_service(monkeypatch):
    from test_session_transfer import active_db
    class Mongo:
        def __init__(self, uri): self.db = None
        async def connect(self): self.db = active_db()
        def close(self): self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET,
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        assert isinstance(app.state.user_profile_service, UserProfileService)
    assert app.state.user_profile_service is None


def test_cancellation_propagates_and_never_returns_profile():
    async def scenario():
        doc = active_record(); db = FakeDB([doc]); ready = asyncio.Event()
        async def block():
            ready.set()
            await asyncio.Event().wait()
        db.users.before_read = block
        task = asyncio.create_task(UserProfileService(db).read(principal(doc)))
        await asyncio.wait_for(ready.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError): await task
        assert len(db.users.calls) == 1
    run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
def test_live_profile_session_version_recheck():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=5000)
        name = "firangi_profile_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await create_indexes(db)
            doc = active_record()
            await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(doc)
            token = token_for(doc)
            session = await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
            assert (await UserProfileService(db).read(session))["email"] == doc["email"]
            await db.users.with_options(write_concern=WriteConcern("majority")).update_one({"_id": doc["_id"]}, {"$inc": {"session_version": 1}})
            with pytest.raises(SessionRevoked): await UserProfileService(db).read(session)
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())



def test_profile_edit_endpoint_is_not_enabled():
    app = create_app(Settings(_env_file=None))
    client = TestClient(app, client=("127.0.0.1", 1))
    response = client.patch("/auth/profile", json={"name": "New name", "language_pref": "hi"})
    assert response.status_code == 405
    assert response.headers["cache-control"] == "no-store"
    assert "New name" not in response.text


def test_invalid_profile_unicode_returns_sanitized_unavailable():
    doc = active_record(); user = principal(doc); db = FakeDB([doc])
    original = db.users.find_one
    async def malformed(*args, **kwargs):
        result = await original(*args, **kwargs)
        result["name"] = "private-\ud800-name"
        return result
    db.users.find_one = malformed
    app = create_app(Settings(_env_file=None))
    app.dependency_overrides[require_active_session] = lambda: user
    app.state.rate_limiter = FakeLimiter()
    app.state.user_profile_service = UserProfileService(db)
    client = TestClient(app, client=("127.0.0.1", 1))
    response = client.get("/auth/profile")
    assert response.status_code == 503 and "private" not in response.text
    assert response.headers["cache-control"] == "no-store"
