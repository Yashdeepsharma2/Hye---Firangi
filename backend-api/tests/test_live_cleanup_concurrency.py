"""Single-node replica interleaving checks, not a failover or load test."""
import asyncio
from datetime import datetime, timedelta, timezone
import os
import uuid

from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
import pytest

from app.core.active_session import ActiveSessionGuard
from app.db.mongo import create_indexes
from app.services.session_cleanup import SessionCleanup
from test_live_session_guard_interleavings import GatedDatabase, TouchGate
from test_session_cleanup_guards import SECRET, token_for, user_doc

pytestmark = pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"),
                                reason="isolated MongoDB replica required")


def run_scenario(scenario):
    async def wrapper():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_cleanup_test_" + uuid.uuid4().hex]
        try:
            await create_indexes(db)
            await scenario(db)
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    asyncio.run(wrapper())


def test_live_touch_before_cleanup_atomic_write_preserves_fresh_session():
    async def scenario(db):
        doc = user_doc(session_last_activity_at=datetime.now(timezone.utc) - timedelta(minutes=31))
        await db.users.insert_one(doc)
        gate = TouchGate()
        cleanup = SessionCleanup(GatedDatabase(db, gate))
        task = asyncio.create_task(cleanup.run_once())
        try:
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            # Simulate a successful touch by another request just before cleanup's write.
            fresh = datetime.now(timezone.utc)
            await db.users.update_one({"_id": doc["_id"]}, {"$set": {"session_last_activity_at": fresh}})
            gate.release.set()
            await asyncio.wait_for(task, timeout=8)
            result = await db.users.find_one({"_id": doc["_id"]})
            assert result["active_session_id"] == doc["active_session_id"]
            assert result["session_version"] == doc["session_version"]
            await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token_for(doc))
        finally:
            gate.release.set()
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    run_scenario(scenario)


def test_live_multiple_cleanup_workers_revoke_each_stale_session_once():
    async def scenario(db):
        records = []
        for i in range(8):
            doc = user_doc(session_last_activity_at=datetime.now(timezone.utc) - timedelta(minutes=31))
            doc["email"] = f"user{i}@example.com"
            records.append(doc)
        await db.users.insert_many(records)
        fresh = user_doc(session_last_activity_at=datetime.now(timezone.utc))
        fresh["email"] = "fresh@example.com"
        await db.users.insert_one(fresh)
        await asyncio.gather(*(SessionCleanup(db).run_once() for _ in range(3)))
        for old in records:
            stored = await db.users.find_one({"_id": old["_id"]})
            assert stored["active_session_id"] is None
            assert stored["session_version"] == old["session_version"] + 1
        stored = await db.users.find_one({"_id": fresh["_id"]})
        assert stored["active_session_id"] == fresh["active_session_id"]
        assert stored["session_version"] == fresh["session_version"]
    run_scenario(scenario)


def test_live_user_and_owner_guards_enforce_role_isolation():
    from app.core.owner_session import OwnerSessionGuard
    from app.core.security import InvalidAccessToken
    from test_session_cleanup_guards import owner_doc, owner_token

    async def scenario(db):
        user = user_doc(session_last_activity_at=datetime.now(timezone.utc))
        owner = owner_doc()
        await db.users.insert_one(user)
        await db.owner_config.insert_one(owner)
        user_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        owner_guard = OwnerSessionGuard(db, secret=SecretStr(SECRET))
        await user_guard.validate(token_for(user))
        await owner_guard.validate(owner_token(owner))
        with pytest.raises(InvalidAccessToken):
            await owner_guard.validate(token_for(user))
        with pytest.raises(InvalidAccessToken):
            await user_guard.validate(owner_token(owner))
    run_scenario(scenario)


def test_live_session_expiry_rejects_past_and_accepts_future_server_time():
    from app.core.active_session import SessionRevoked

    async def scenario(db):
        doc = user_doc(session_last_activity_at=datetime.now(timezone.utc))
        await db.users.insert_one(doc)
        guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        token = token_for(doc)
        await db.users.update_one({"_id": doc["_id"]}, [{"$set": {
            "session_expires_at": {"$dateAdd": {"startDate": "$$NOW", "unit": "second", "amount": 60}}
        }}])
        await guard.validate(token)
        await db.users.update_one({"_id": doc["_id"]}, [{"$set": {
            "session_expires_at": {"$dateSubtract": {"startDate": "$$NOW", "unit": "second", "amount": 1}}
        }}])
        with pytest.raises(SessionRevoked):
            await guard.validate(token)
    run_scenario(scenario)


def test_live_idle_boundary_accepts_recent_and_rejects_stale_server_time():
    from app.core.active_session import SessionRevoked

    async def scenario(db):
        doc = user_doc(session_last_activity_at=datetime.now(timezone.utc))
        await db.users.insert_one(doc)
        guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        token = token_for(doc)
        # Leave a margin for CI scheduling while exercising both sides of 30 min.
        await db.users.update_one({"_id": doc["_id"]}, [{"$set": {
            "session_last_activity_at": {"$dateSubtract": {"startDate": "$$NOW", "unit": "second", "amount": 1790}}
        }}])
        await guard.validate(token)
        await db.users.update_one({"_id": doc["_id"]}, [{"$set": {
            "session_last_activity_at": {"$dateSubtract": {"startDate": "$$NOW", "unit": "second", "amount": 1801}}
        }}])
        with pytest.raises(SessionRevoked):
            await guard.validate(token)
    run_scenario(scenario)


def test_live_login_replacement_before_cleanup_preserves_new_session():
    """Pause cleanup before its atomic write while login replaces a stale session."""
    from app.core.security import verify_access_token
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD

    async def scenario(db):
        old = user_doc(session_last_activity_at=datetime.now(timezone.utc) - timedelta(minutes=31))
        await db.users.insert_one(old)
        gate = TouchGate()
        task = asyncio.create_task(SessionCleanup(GatedDatabase(db, gate)).run_once())
        login = LoginService(db, secret=SecretStr(SECRET))
        try:
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            token = await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            claims = verify_access_token(token, secret=SECRET)
            gate.release.set()
            await asyncio.wait_for(task, timeout=8)
            saved = await db.users.find_one({"_id": old["_id"]})
            assert saved["active_session_id"] == claims["session_id"]
            assert saved["session_version"] == old["session_version"] + 1
            await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
        finally:
            gate.release.set()
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await login.close()
    run_scenario(scenario)


def test_live_cleanup_before_login_allows_new_session():
    from app.core.security import verify_access_token
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD

    async def scenario(db):
        old = user_doc(session_last_activity_at=datetime.now(timezone.utc) - timedelta(minutes=31))
        await db.users.insert_one(old)
        await SessionCleanup(db).run_once()
        revoked = await db.users.find_one({"_id": old["_id"]})
        assert revoked["active_session_id"] is None
        assert revoked["session_version"] == old["session_version"] + 1
        login = LoginService(db, secret=SecretStr(SECRET))
        try:
            token = await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            claims = verify_access_token(token, secret=SECRET)
            saved = await db.users.find_one({"_id": old["_id"]})
            assert saved["active_session_id"] == claims["session_id"]
            assert saved["session_version"] == old["session_version"] + 2
            await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
        finally:
            await login.close()
    run_scenario(scenario)


def test_live_logout_and_cleanup_interleavings_do_not_double_revoke():
    from app.core.active_session import SessionRevoked
    from app.services.logout import LogoutService

    class PauseLogoutCollection:
        def __init__(self, collection, gate):
            self.collection, self.gate = collection, gate
        def with_options(self, **options):
            return PauseLogoutCollection(self.collection.with_options(**options), self.gate)
        async def update_one(self, *args, **kwargs):
            self.gate.arrived.set()
            await self.gate.release.wait()
            return await self.collection.update_one(*args, **kwargs)

    class PauseLogoutDatabase:
        def __init__(self, db, gate):
            self.db, self.gate = db, gate
        def __getitem__(self, name):
            return PauseLogoutCollection(self.db[name], self.gate)

    async def scenario(db):
        doc = user_doc(session_last_activity_at=datetime.now(timezone.utc))
        await db.users.insert_one(doc)
        guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        principal = await guard.validate(token_for(doc))
        gate = TouchGate()
        cleanup = asyncio.create_task(SessionCleanup(GatedDatabase(db, gate)).run_once())
        try:
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            # Cleanup is already in flight; logout wins while the session is live.
            await LogoutService(db).logout(principal)
            gate.release.set()
            await asyncio.wait_for(cleanup, timeout=8)
            saved = await db.users.find_one({"_id": doc["_id"]})
            assert saved["active_session_id"] is None
            assert saved["session_version"] == doc["session_version"] + 1
        finally:
            gate.release.set()
            if not cleanup.done():
                cleanup.cancel()
                await asyncio.gather(cleanup, return_exceptions=True)

        await db.users.delete_many({})
        await db.users.insert_one(doc)
        principal = await guard.validate(token_for(doc))
        gate = TouchGate()
        logout = asyncio.create_task(LogoutService(PauseLogoutDatabase(db, gate)).logout(principal))
        try:
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            # Expiry and cleanup win while logout is paused before its write.
            await db.users.update_one({"_id": doc["_id"]}, {"$set": {
                "session_last_activity_at": datetime.now(timezone.utc) - timedelta(minutes=31)}})
            await SessionCleanup(db).run_once()
            gate.release.set()
            with pytest.raises(SessionRevoked):
                await asyncio.wait_for(logout, timeout=8)
            saved = await db.users.find_one({"_id": doc["_id"]})
            assert saved["active_session_id"] is None
            assert saved["session_version"] == doc["session_version"] + 1
        finally:
            gate.release.set()
            if not logout.done():
                logout.cancel()
                await asyncio.gather(logout, return_exceptions=True)
    run_scenario(scenario)


def test_live_reset_commit_during_login_rejects_old_password_acquisition(monkeypatch):
    from app.services.login import InvalidCredentials, LoginService, LoginUnavailable
    from test_login import EMAIL, PASSWORD
    from test_password_reset import CODE, NEW, db_with_user, svc as reset_service
    from test_signup_verification import FakeQueue

    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)

    async def scenario(db):
        doc = db_with_user().docs["users"][0]
        # An empty session makes login acquisition possible with the old hash.
        doc.update(active_session_id=None, session_expires_at=None, session_last_activity_at=None,
                   session_started_at=None, session_phone_label=None)
        await db.users.insert_one(doc)
        reset = reset_service(db, FakeQueue())
        gate = TouchGate()
        login = LoginService(GatedDatabase(db, gate), secret=SecretStr(SECRET))
        task = None
        try:
            await reset.request(email=EMAIL)
            task = asyncio.create_task(login.login(email=EMAIL, password=PASSWORD, phone_label="My phone"))
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            assert await reset.confirm(email=EMAIL, otp=CODE, new_password=NEW)
            gate.release.set()
            with pytest.raises(LoginUnavailable):
                await asyncio.wait_for(task, timeout=8)
            with pytest.raises(InvalidCredentials):
                await login.authenticate(email=EMAIL, password=PASSWORD)
            new_token = await login.login(email=EMAIL, password=NEW, phone_label="My phone")
            await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(new_token)
        finally:
            gate.release.set()
            if task is not None and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await login.close()
            await reset.close()
    run_scenario(scenario)


def test_live_password_reset_and_transfer_concurrent_commits(monkeypatch):
    from app.core.active_session import SessionRevoked
    from app.core.security import create_access_token, verify_password
    from app.models.user import User
    from test_login import EMAIL, PASSWORD
    from test_password_reset import CODE, NEW, svc as reset_service
    from test_session_transfer import active_db, service as transfer_service
    from test_signup_verification import FakeQueue

    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)

    async def scenario(db):
        original = active_db().docs["users"][0]
        await db.users.insert_one(original)
        queue = FakeQueue()
        reset = reset_service(db, queue)
        transfer = transfer_service(db, queue)
        try:
            snapshot = User.model_validate(original)
            await transfer.start(snapshot)
            await reset.request(email=EMAIL)
            # Fresh snapshot includes transfer generation but still binds the old
            # session/version. Transaction retry is left to the Mongo driver.
            snapshot = User.model_validate(await db.users.find_one({"_id": original["_id"]}))
            transfer_token, reset_result = await asyncio.gather(
                transfer.confirm(snapshot, otp=CODE, phone_label="My phone"),
                reset.confirm(email=EMAIL, otp=CODE, new_password=NEW),
            )
            assert reset_result is True
            saved = await db.users.find_one({"_id": original["_id"]})
            assert saved["active_session_id"] is None
            assert verify_password(NEW, saved["password_hash"])
            assert not verify_password(PASSWORD, saved["password_hash"])
            assert saved["session_version"] in (original["session_version"] + 1, original["session_version"] + 2)
            old_token = create_access_token(email=EMAIL, role="user", session_id=original["active_session_id"],
                                            session_version=original["session_version"], secret=SECRET)
            guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            with pytest.raises(SessionRevoked):
                await guard.validate(old_token)
            if transfer_token:
                with pytest.raises(SessionRevoked):
                    await guard.validate(transfer_token)
        finally:
            await reset.close()
    run_scenario(scenario)


def test_live_login_commit_during_reset_is_revoked_by_reset(monkeypatch):
    from app.core.active_session import SessionRevoked
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD
    from test_password_reset import CODE, NEW, db_with_user, svc as reset_service
    from test_signup_verification import FakeQueue

    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)

    class PauseOtpCollection:
        def __init__(self, collection, gate):
            self.collection, self.gate = collection, gate
        def __getattr__(self, name):
            return getattr(self.collection, name)
        async def update_one(self, *args, **kwargs):
            if not self.gate.arrived.is_set():
                self.gate.arrived.set()
                await self.gate.release.wait()
            return await self.collection.update_one(*args, **kwargs)

    class PauseResetDatabase:
        def __init__(self, db, gate):
            self.db, self.gate, self.client = db, gate, db.client
        def __getitem__(self, name):
            return PauseOtpCollection(self.db[name], self.gate) if name == "email_otps" else self.db[name]

    async def scenario(db):
        doc = db_with_user().docs["users"][0]
        doc.update(active_session_id=None, session_expires_at=None, session_last_activity_at=None,
                   session_started_at=None, session_phone_label=None)
        await db.users.insert_one(doc)
        gate = TouchGate()
        reset = reset_service(PauseResetDatabase(db, gate), FakeQueue())
        login = LoginService(db, secret=SecretStr(SECRET))
        task = None
        try:
            await reset.request(email=EMAIL)
            task = asyncio.create_task(reset.confirm(email=EMAIL, otp=CODE, new_password=NEW))
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            token = await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            gate.release.set()
            assert await asyncio.wait_for(task, timeout=8)
            saved = await db.users.find_one({"_id": doc["_id"]})
            assert saved["active_session_id"] is None
            with pytest.raises(SessionRevoked):
                await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(token)
            new_token = await login.login(email=EMAIL, password=NEW, phone_label="My phone")
            await ActiveSessionGuard(db, secret=SecretStr(SECRET)).validate(new_token)
        finally:
            gate.release.set()
            if task is not None and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await login.close()
            await reset.close()
    run_scenario(scenario)


def test_live_cleanup_query_plan_and_account_ttl_guard():
    """Measure a small unsharded fixture; never extrapolate to production scale."""
    async def scenario(db):
        now = datetime.now(timezone.utc)
        docs = []
        for i in range(30):
            doc = user_doc(session_last_activity_at=now - timedelta(minutes=40) if i < 15 else now)
            doc["email"] = f"explain{i}@example.com"
            docs.append(doc)
        await db.users.insert_many(docs)
        await db.owner_config.insert_one({"_id": "primary", "active_session_id": str(uuid.uuid4()),
            "session_version": 2, "session_expires_at": now + timedelta(minutes=10),
            "session_last_activity_at": now - timedelta(minutes=15)})
        user_plan = await db.command({"explain": {"find": "users", "filter": SessionCleanup._query(1800000, False)},
                                      "verbosity": "executionStats"})
        owner_plan = await db.command({"explain": {"find": "owner_config", "filter": SessionCleanup._query(600000, True)},
                                       "verbosity": "executionStats"})
        assert user_plan["executionStats"]["nReturned"] == 15
        assert user_plan["executionStats"]["totalDocsExamined"] >= 15
        assert owner_plan["executionStats"]["nReturned"] == 1
        assert owner_plan["executionStats"]["totalDocsExamined"] == 1
        for collection in (db.users, db.owner_config):
            indexes = await collection.index_information()
            for info in indexes.values():
                if "expireAfterSeconds" in info:
                    assert not {"session_expires_at", "session_last_activity_at"} & {key for key, _ in info["key"]}
    run_scenario(scenario)
