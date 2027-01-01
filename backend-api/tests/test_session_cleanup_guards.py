"""Idle-session enforcement, atomic cleanup, and owner-only route coverage."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from bson import Int64
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern

from app.config import Settings
from app.core.active_session import ActiveSessionGuard, SessionCheckUnavailable, SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from app.core.security import InvalidAccessToken, create_access_token, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.services.login import LoginService
from app.services.session_cleanup import SessionCleanup
from app.services.session_transfer import SessionTransferService
from test_active_session import GuardDB, token_for
from test_login import EMAIL, PASSWORD, SECRET, FakeDB as LoginDB, user_record
from test_owner_login import matches, owner_record
from test_session_transfer import active_db, snapshot
from test_signup_verification import FakeQueue, run


def now(): return datetime.now(timezone.utc)


def user_doc(**kwargs):
    return user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                       session_expires_at=now() + timedelta(hours=1), **kwargs)


def owner_doc():
    doc = owner_record()
    doc.update(active_session_id=str(uuid.uuid4()), session_version=2,
               session_expires_at=now() + timedelta(minutes=15), session_last_activity_at=now())
    return doc


def owner_token(doc):
    return create_access_token(email=doc["email"], role="owner", session_id=doc["active_session_id"],
                               session_version=doc["session_version"], secret=SECRET, ttl_seconds=900)


class Collection:
    def __init__(self, db, name): self.db, self.name = db, name
    def with_options(self, **kwargs):
        self.db.options.append((self.name, kwargs))
        return self
    async def find_one(self, query, projection, *, max_time_ms, hint):
        assert hint == ("_id_" if self.name == "owner_config" else "users_email_unique")
        if self.db.read_failure: raise RuntimeError("secret read failure")
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                return {key: copy.deepcopy(doc[key]) for key, enabled in projection.items() if enabled and key in doc}
        return None
    async def find_one_and_update(self, query, update, *, return_document, maxTimeMS, collation=None):
        if "$currentDate" in update:
            assert collation is not None and collation.document == {"locale": "simple"}
        if self.db.before_write is not None:
            action, self.db.before_write = self.db.before_write, None
            action()
        if self.db.write_failure: raise RuntimeError("secret write failure")
        for doc in self.db.docs[self.name]:
            if matches(doc, query):
                doc.update(update.get("$set", {}))
                for key, val in update.get("$inc", {}).items(): doc[key] = doc.get(key, 0) + val
                for key in update.get("$currentDate", {}): doc[key] = now()
                self.db.updates.append((self.name, copy.deepcopy(query)))
                return copy.deepcopy(doc)
        return None


class DB:
    def __init__(self, users=None, owners=None):
        self.docs = {"users": users or [], "owner_config": owners or []}
        self.options, self.updates = [], []
        self.before_write = None
        self.read_failure = self.write_failure = False
    def __getitem__(self, name): return Collection(self, name)


def test_user_idle_touch_expiry_legacy_and_token_lifetime():
    async def scenario():
        doc = user_doc(session_last_activity_at=now() - timedelta(minutes=29))
        db = DB(users=[doc])
        token = token_for(doc)
        guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        before = doc["session_last_activity_at"]
        await guard.validate(token)
        assert doc["session_last_activity_at"] > before
        assert any(opt.get("write_concern") == WriteConcern("majority") for _, opt in db.options)
        doc["session_last_activity_at"] = now() - timedelta(minutes=31)
        with pytest.raises(SessionRevoked): await guard.validate(token)
        assert doc["session_last_activity_at"] < before
        doc.pop("session_last_activity_at")
        with pytest.raises(SessionRevoked): await guard.validate(token)
        doc["session_last_activity_at"] = now()
        doc["session_expires_at"] = now() - timedelta(seconds=1)
        with pytest.raises(SessionRevoked): await guard.validate(token)
    run(scenario())


def test_owner_guard_route_role_revocation_and_no_leaks():
    doc, user = owner_doc(), user_doc()
    db = DB(owners=[doc], users=[user])
    app = create_app(Settings(_env_file=None))
    app.state.owner_session_guard = OwnerSessionGuard(db, secret=SecretStr(SECRET))
    app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
    client = TestClient(app, client=("127.0.0.1", 1))
    token = owner_token(doc)
    response = client.get("/owner/session", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 200 and response.json() == {"active": True}
    assert response.headers["cache-control"] == "no-store" and token not in response.text
    user_token = token_for(user)
    assert client.get("/owner/session", headers={"Authorization": "Bearer " + user_token}).status_code == 401
    assert client.get("/auth/session", headers={"Authorization": "Bearer " + token}).status_code == 401
    doc["session_version"] += 1
    assert client.get("/owner/session", headers={"Authorization": "Bearer " + token}).status_code == 401
    doc["session_version"] -= 1
    doc["is_owner"] = False
    assert client.get("/owner/session", headers={"Authorization": "Bearer " + token}).status_code == 401
    doc["is_owner"] = True
    doc["session_last_activity_at"] = now() - timedelta(minutes=11)
    assert client.get("/owner/session", headers={"Authorization": "Bearer " + token}).status_code == 401
    db.read_failure = True
    result = client.get("/owner/session", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 503 and "secret" not in result.text
    app.state.owner_session_guard = None
    assert client.get("/owner/session", headers={"Authorization": "Bearer " + token}).status_code == 503


@pytest.mark.parametrize("change", ["replace", "ban", "idle", "write_failure"])
def test_user_rechecked_during_touch(change):
    async def scenario():
        doc = user_doc()
        db = DB(users=[doc])
        token = token_for(doc)
        def race():
            if change == "replace": doc.update(session_version=4, active_session_id=str(uuid.uuid4()))
            if change == "ban": doc["is_banned"] = True
            if change == "idle": doc["session_last_activity_at"] = now() - timedelta(minutes=31)
            if change == "write_failure": db.write_failure = True
        db.before_write = race
        error = SessionCheckUnavailable if change == "write_failure" else SessionRevoked
        with pytest.raises(error): await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
        if change == "replace": assert doc["session_version"] == 4
    run(scenario())


def test_owner_rechecked_during_touch():
    async def scenario():
        doc = owner_doc()
        db = DB(owners=[doc])
        token = owner_token(doc)
        db.before_write = lambda: doc.update(session_version=3, active_session_id=str(uuid.uuid4()))
        with pytest.raises(SessionRevoked): await OwnerSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
        assert doc["session_version"] == 3
    run(scenario())


def test_idle_login_replaces_session_but_live_session_not_replaced():
    async def scenario():
        doc = user_doc(session_last_activity_at=now() - timedelta(minutes=31))
        db = LoginDB([doc])
        svc = LoginService(db, secret=SecretStr(SECRET))
        token = await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert verify_access_token(token, secret=SECRET)["session_version"] == 4
        assert doc["session_last_activity_at"] > now() - timedelta(seconds=5)
        await svc.close()
        doc = user_doc(session_last_activity_at=None)  # old records require reauthentication
        svc = LoginService(LoginDB([doc]), secret=SecretStr(SECRET))
        token = await svc.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert verify_access_token(token, secret=SECRET)["session_version"] == 4
        await svc.close()
    run(scenario())


def test_transfer_rejects_idle_session(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: "123456")
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await svc.start(snapshot(db))
        assert len(queue.jobs) == 1
        db.docs["users"][0]["session_last_activity_at"] = now() - timedelta(minutes=31)
        assert await svc.confirm(snapshot(db), otp="123456", phone_label="My phone") is None
        await svc.start(snapshot(db))
        assert len(queue.jobs) == 1
    run(scenario())


def test_cleanup_bounded_and_not_delete_accounts_or_live_replacements():
    async def scenario():
        stale = [user_doc(session_last_activity_at=now() - timedelta(minutes=31)) for _ in range(3)]
        live = user_doc()
        owner = owner_doc()
        owner["session_last_activity_at"] = now() - timedelta(minutes=11)
        db = DB(users=stale + [live], owners=[owner])
        svc = SessionCleanup(db, batch_size=2)
        await svc.run_once()
        assert len(db.docs["users"]) == 4
        assert sum(d["active_session_id"] is None for d in stale) == 2
        assert all(d["session_version"] == 4 for d in stale[:2])
        assert owner["active_session_id"] is None and owner["session_version"] == 3
        assert live["active_session_id"] is not None
        await svc.run_once()
        assert all(d["active_session_id"] is None for d in stale)
        assert live["active_session_id"] is not None
        # A stale candidate refreshed/replaced before the actual update is not cleared.
        stale_doc = user_doc(session_last_activity_at=now() - timedelta(minutes=40))
        db = DB(users=[stale_doc])
        def replacement():
            stale_doc.update(active_session_id=str(uuid.uuid4()), session_version=4, session_last_activity_at=now())
        db.before_write = replacement
        await SessionCleanup(db).run_once()
        assert stale_doc["session_version"] == 4 and stale_doc["active_session_id"] is not None
    run(scenario())


def test_cleanup_worker_lifecycle_and_failure():
    async def scenario():
        db = DB()
        db.write_failure = True
        svc = SessionCleanup(db, interval_seconds=0.01)
        svc.start()
        await asyncio.sleep(0.025)
        assert not svc._task.done()
        await svc.close()
        assert svc._task is None
    run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
def test_live_owner_user_idle_cleanup():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=5000)
        db = client["firangi_idle_test_" + uuid.uuid4().hex]
        try:
            await create_indexes(db)
            user, owner = user_doc(), owner_doc()
            await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(user)
            await db.owner_config.with_options(write_concern=WriteConcern("majority")).insert_one(owner)
            ug = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            og = OwnerSessionGuard(db, secret=SecretStr(SECRET))
            await ug.validate(token_for(user))
            await og.validate(owner_token(owner))
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"session_last_activity_at": now() - timedelta(minutes=31)}})
            await db.owner_config.update_one({"_id": "primary"}, {"$set": {"session_last_activity_at": now() - timedelta(minutes=11)}})
            with pytest.raises(SessionRevoked): await ug.validate(token_for(user))
            with pytest.raises(SessionRevoked): await og.validate(owner_token(owner))
            await SessionCleanup(db).run_once()
            assert (await db.users.find_one({"_id": user["_id"]}))["active_session_id"] is None
            assert (await db.owner_config.find_one({"_id": "primary"}))["active_session_id"] is None
        finally:
            await client.drop_database(db.name)
            client.close()
    run(scenario())


def test_owner_role_token_without_current_database_session_is_not_authorized():
    async def scenario():
        doc = owner_doc()
        token = create_access_token(email=doc["email"], role="owner", session_id=str(uuid.uuid4()),
                                    session_version=doc["session_version"], secret=SECRET)
        with pytest.raises(SessionRevoked):
            await OwnerSessionGuard(DB(owners=[doc]), secret=SecretStr(SECRET)).validate(token)
    run(scenario())


def test_logout_rechecks_idle_after_guard():
    from app.services.logout import LogoutService
    from test_logout import LogoutDB
    async def scenario():
        db = active_db()
        principal = await ActiveSessionGuard(GuardDB(lambda: db.docs["users"]), secret=SecretStr(SECRET)).validate(
            token_for(db.docs["users"][0]))
        logout = LogoutDB(db)
        logout.users.before = lambda docs: docs[0].update(session_last_activity_at=now() - timedelta(minutes=31))
        with pytest.raises(SessionRevoked): await LogoutService(logout).logout(principal)
        assert db.docs["users"][0]["active_session_id"] is not None
    run(scenario())


def test_lifecycle_starts_and_stops_cleanup_and_owner_guard(monkeypatch):
    class Mongo:
        def __init__(self, uri): self.db = None
        async def connect(self): self.db = DB()
        def close(self): self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET, brevo_smtp_user="",
                              brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        cleanup = app.state.session_cleanup
        assert isinstance(app.state.owner_session_guard, OwnerSessionGuard)
        assert cleanup._task is not None
    assert cleanup._task is None and app.state.owner_session_guard is None


@pytest.mark.parametrize("interval,batch", [
    (True, 1), (False, 1), (float("nan"), 1), (float("inf"), 1), (0, 1), (-1, 1),
    (86_401, 1), (10**1000, 1), ("1", 1), (1, True), (1, 0), (1, 101), (1, 1.5),
])
def test_cleanup_rejects_unbounded_or_invalid_configuration(interval, batch):
    with pytest.raises(ValueError):
        SessionCleanup(DB(), interval_seconds=interval, batch_size=batch)
