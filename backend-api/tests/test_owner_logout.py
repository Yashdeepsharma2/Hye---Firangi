"""Owner logout behavior. Fake Mongo tests cannot replace replica-set verification."""
import asyncio
import copy
import os
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr

from app.config import Settings
from app.core.active_session import SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from app.core.security import InvalidAccessToken
from app.main import create_app
from app.services.owner_logout import OwnerLogoutService, OwnerLogoutUnavailable
from test_login import SECRET
from test_logout import _matches
from test_session_cleanup_guards import owner_doc, owner_token
from test_signup_verification import run


def now():
    return datetime.now(timezone.utc)


class OwnerCollection:
    def __init__(self, doc):
        self.doc = doc
        self.lock = asyncio.Lock()
        self.options = []
        self.before = None
        self.failure = None
        self.calls = []
        self.server_time = None

    def with_options(self, **kwargs):
        self.options.append(kwargs)
        return self

    async def find_one(self, query, projection, *, hint, max_time_ms):
        assert hint == "_id_"
        async with self.lock:
            if not _matches(self.doc, query, now=self.server_time or now()):
                return None
            return {key: copy.deepcopy(self.doc[key]) for key, enabled in projection.items() if enabled and key in self.doc}

    async def find_one_and_update(self, query, update, *, return_document, maxTimeMS, collation):
        assert collation.document == {"locale": "simple"}
        async with self.lock:
            if not _matches(self.doc, query, now=self.server_time or now()):
                return None
            self.doc["session_last_activity_at"] = now()
            return copy.deepcopy(self.doc)

    async def update_one(self, query, update, *, collation):
        assert collation.document == {"locale": "simple"}
        self.calls.append(copy.deepcopy(query))
        async with self.lock:
            if self.before:
                action, self.before = self.before, None
                action(self.doc)
            if self.failure == "error":
                raise RuntimeError("private credential")
            if self.failure == "unacknowledged":
                return SimpleNamespace(acknowledged=False)
            if self.failure == "bad_result":
                return SimpleNamespace(acknowledged=True, matched_count=1, modified_count=0)
            if not _matches(self.doc, query, now=self.server_time or now()):
                return SimpleNamespace(acknowledged=True, matched_count=0, modified_count=0)
            self.doc.update(update["$set"])
            self.doc["session_version"] += update["$inc"]["session_version"]
            if self.failure == "unknown":
                raise RuntimeError("private uncertain write")
            return SimpleNamespace(acknowledged=True, matched_count=1, modified_count=1)


class OwnerDB:
    def __init__(self, doc):
        self.collection = OwnerCollection(doc)

    def __getitem__(self, name):
        assert name == "owner_config"
        return self.collection


def guard(db):
    return OwnerSessionGuard(db, secret=SecretStr(SECRET))


def test_logout_uses_installed_motor_update_one_signature():
    """Bind actual call to Motor's public signature; fake DB still isn't a replica."""
    from inspect import signature
    from motor.motor_asyncio import AsyncIOMotorCollection
    class DriverSignatureCollection(OwnerCollection):
        async def update_one(self, *args, **kwargs):
            signature(AsyncIOMotorCollection.update_one).bind(self, *args, **kwargs)
            return await super().update_one(*args, **kwargs)
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        db.collection = DriverSignatureCollection(doc)
        principal = await guard(db).validate(owner_token(doc))
        await OwnerLogoutService(db).logout(principal)
        assert doc["active_session_id"] is None
    run(scenario())


def test_logout_revokes_owner_and_preserves_account():
    async def scenario():
        doc = owner_doc()
        original = copy.deepcopy(doc)
        db = OwnerDB(doc)
        token = owner_token(doc)
        principal = await guard(db).validate(token)
        await OwnerLogoutService(db).logout(principal)
        assert doc["session_version"] == original["session_version"] + 1
        assert all(doc[x] is None for x in ("active_session_id", "session_expires_at", "session_last_activity_at"))
        assert doc["password_hash"] == original["password_hash"] and doc["email"] == original["email"]
        assert db.collection.options[-1]["write_concern"].document == {"w": "majority"}
        assert "$$NOW" in repr(db.collection.calls[0])
        with pytest.raises(SessionRevoked):
            await guard(db).validate(token)
    run(scenario())


@pytest.mark.parametrize("change", ["session", "version", "owner", "email", "expired", "idle"])
def test_changed_owner_session_is_not_cleared(change):
    async def scenario():
        doc = owner_doc()
        db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        def change_record(row):
            if change == "session": row.update(active_session_id=str(uuid.uuid4()), session_version=3)
            if change == "version": row["session_version"] += 1
            if change == "owner": row["is_owner"] = False
            if change == "email": row["email"] = "different@example.com"
            if change == "expired": row["session_expires_at"] = now() - timedelta(seconds=1)
            if change == "idle": row["session_last_activity_at"] = now() - timedelta(minutes=11)
        db.collection.before = change_record
        with pytest.raises(SessionRevoked):
            await OwnerLogoutService(db).logout(principal)
        assert doc["active_session_id"] is not None
    run(scenario())


@pytest.mark.parametrize("field", ["email", "is_owner", "active_session_id", "session_version", "session_expires_at"])
def test_array_fields_fail_scalar_guards(field):
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        doc[field] = [doc[field]]
        before = copy.deepcopy(doc)
        with pytest.raises(SessionRevoked):
            await OwnerLogoutService(db).logout(principal)
        assert doc == before
    run(scenario())


def test_invalid_and_expired_principals_fail_closed():
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        for value in (None, replace(principal, session_version=True), replace(principal, session_version=2**63 - 1),
                      replace(principal, token_expires_at=datetime.now())):
            with pytest.raises(OwnerLogoutUnavailable):
                await OwnerLogoutService(db).logout(value)
        with pytest.raises(InvalidAccessToken):
            await OwnerLogoutService(db).logout(replace(principal, token_expires_at=now() - timedelta(seconds=1)))
        assert not db.collection.calls
        db.collection.server_time = principal.token_expires_at + timedelta(seconds=1)
        with pytest.raises(SessionRevoked):
            await OwnerLogoutService(db).logout(principal)
    run(scenario())


@pytest.mark.parametrize("failure", ["error", "unknown", "unacknowledged", "bad_result"])
def test_write_failure_is_sanitized_and_may_have_committed(failure):
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        db.collection.failure = failure
        with pytest.raises(OwnerLogoutUnavailable) as exc:
            await OwnerLogoutService(db).logout(principal)
        assert "private" not in str(exc.value)
        assert (doc["active_session_id"] is None) == (failure == "unknown")
    run(scenario())


def test_concurrent_logout_only_one_mutation_succeeds():
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        service = OwnerLogoutService(db)
        results = await asyncio.gather(service.logout(principal), service.logout(principal), return_exceptions=True)
        assert sum(x is None for x in results) == 1
        assert sum(isinstance(x, SessionRevoked) for x in results) == 1
        assert doc["session_version"] == principal.session_version + 1
    run(scenario())


def test_timeout_does_not_blindly_retry(monkeypatch):
    import app.services.owner_logout as module
    monkeypatch.setattr(module, "_WRITE_TIMEOUT_SECONDS", 0.01)
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        calls = []
        async def hanging(*args, **kwargs):
            calls.append(1)
            await asyncio.Event().wait()
        db.collection.update_one = hanging
        with pytest.raises(OwnerLogoutUnavailable):
            await OwnerLogoutService(db).logout(principal)
        assert calls == [1]
    run(scenario())


def test_cancel_after_commit_does_not_falsely_report_success():
    async def scenario():
        doc = owner_doc(); db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        original = db.collection.update_one
        committed = asyncio.Event()
        async def wait_after_write(*args, **kwargs):
            result = await original(*args, **kwargs)
            committed.set()
            await asyncio.Event().wait()
            return result
        db.collection.update_one = wait_after_write
        task = asyncio.create_task(OwnerLogoutService(db).logout(principal))
        await asyncio.wait_for(committed.wait(), 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert doc["active_session_id"] is None
    run(scenario())


def test_pending_owner_2fa_is_invalidated_by_logout(monkeypatch):
    from test_owner_login import CODE, FakeDB, FakeQueue, make_service
    from test_login import EMAIL, PASSWORD
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: CODE)
    async def scenario():
        login_db, queue = FakeDB(twofa=True), FakeQueue()
        doc = login_db.docs["owner_config"][0]
        doc.update(active_session_id=str(uuid.uuid4()), session_version=2,
                   session_expires_at=now() + timedelta(minutes=15), session_last_activity_at=now())
        db = OwnerDB(doc)
        principal = await guard(db).validate(owner_token(doc))
        login = make_service(login_db, queue)
        await login.login(await login.authenticate(EMAIL, PASSWORD))
        old_owner = await login.authenticate(EMAIL, PASSWORD)
        assert login_db.docs["email_otps"][0]["owner_session_version"] == principal.session_version
        await OwnerLogoutService(db).logout(principal)
        assert await login.confirm(old_owner, CODE) is None
        assert await login.confirm(await login.authenticate(EMAIL, PASSWORD), CODE) is None
        assert doc["active_session_id"] is None
        await login.close()
    run(scenario())


def test_route_requires_fresh_owner_and_returns_no_content():
    doc = owner_doc(); db = OwnerDB(doc)
    app = create_app(Settings(_env_file=None))
    app.state.owner_session_guard = guard(db)
    app.state.owner_logout_service = OwnerLogoutService(db)
    client = TestClient(app)
    assert client.post("/owner/logout").status_code == 401
    token = owner_token(doc)
    response = client.post("/owner/logout", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 204 and response.content == b""
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/owner/session", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    assert client.post("/owner/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_route_when_service_unavailable_and_user_role_rejected():
    from test_active_session import token_for
    from test_session_cleanup_guards import user_doc
    doc = owner_doc(); db = OwnerDB(doc)
    app = create_app(Settings(_env_file=None))
    app.state.owner_session_guard = guard(db)
    client = TestClient(app)
    assert client.post("/owner/logout", headers={"Authorization": f"Bearer {owner_token(doc)}"}).status_code == 503
    assert client.post("/owner/logout", headers={"Authorization": f"Bearer {token_for(user_doc())}"}).status_code == 401


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated MongoDB replica set not configured")
def test_live_owner_logout():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "test_owner_logout_" + uuid.uuid4().hex
        db = client[name]
        try:
            doc = owner_doc()
            await db.owner_config.insert_one(doc)
            token = owner_token(doc)
            principal = await guard(db).validate(token)
            await OwnerLogoutService(db).logout(principal)
            stored = await db.owner_config.find_one({"_id": "primary"})
            assert stored["active_session_id"] is None and stored["session_version"] == principal.session_version + 1
            with pytest.raises(SessionRevoked):
                await guard(db).validate(token)
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())
