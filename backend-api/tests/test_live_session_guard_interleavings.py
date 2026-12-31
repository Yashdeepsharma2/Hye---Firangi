"""Opt-in real replica tests with controlled pre-touch interleavings.

Use only a disposable replica database. This is not multi-node failover,
production durability, load, or a proof of race-free authorization.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import os
import uuid

from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern
import pytest

from app.core.active_session import ActiveSessionGuard, SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from app.db.mongo import create_indexes
from test_active_session import active_record, token_for
from test_login import SECRET
from test_session_cleanup_guards import owner_doc, owner_token


class TouchGate:
    def __init__(self):
        self.arrived = asyncio.Event()
        self.release = asyncio.Event()


class GatedCollection:
    """Delegate to Motor but pause before dispatching the guard's touch command."""
    def __init__(self, collection, gate):
        self.collection, self.gate = collection, gate

    def with_options(self, **options):
        return GatedCollection(self.collection.with_options(**options), self.gate)

    async def find_one(self, *args, **kwargs):
        return await self.collection.find_one(*args, **kwargs)

    async def find_one_and_update(self, *args, **kwargs):
        self.gate.arrived.set()
        await self.gate.release.wait()
        return await self.collection.find_one_and_update(*args, **kwargs)


class GatedDatabase:
    def __init__(self, db, gate):
        self.db, self.gate = db, gate

    def __getitem__(self, name):
        return GatedCollection(self.db[name], self.gate)


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
@pytest.mark.parametrize("role,change", [
    ("user", "replace"), ("user", "ban"), ("user", "idle"),
    ("owner", "replace"), ("owner", "role_removed"), ("owner", "idle"),
])
def test_live_replaced_banned_or_idle_session_is_not_touched_after_read(role, change, monkeypatch):
    # The gate intentionally pauses application code, so extend only this test's
    # enclosing client-side timeout. MongoDB still receives the usual maxTimeMS.
    monkeypatch.setattr("app.core.active_session._READ_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("app.core.owner_session._READ_TIMEOUT_SECONDS", 10.0)

    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_guard_race_" + uuid.uuid4().hex]
        task = None
        gate = TouchGate()
        try:
            await create_indexes(db)
            document = active_record() if role == "user" else owner_doc()
            token = token_for(document) if role == "user" else owner_token(document)
            collection = db["users" if role == "user" else "owner_config"].with_options(
                write_concern=WriteConcern("majority"))
            await collection.insert_one(document)
            guard_cls = ActiveSessionGuard if role == "user" else OwnerSessionGuard
            guard = guard_cls(GatedDatabase(db, gate), secret=SecretStr(SECRET))
            task = asyncio.create_task(guard.validate(token))
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            if change == "replace":
                changes = {"active_session_id": str(uuid.uuid4()), "session_version": document["session_version"] + 1}
            elif change == "ban":
                changes = {"is_banned": True}
            elif change == "role_removed":
                changes = {"is_owner": False}
            else:
                # Well past either role's idle timeout; preserve BSON milliseconds.
                stale = datetime.now(timezone.utc) - timedelta(hours=1)
                stale = stale.replace(microsecond=(stale.microsecond // 1000) * 1000)
                changes = {"session_last_activity_at": stale}
            result = await collection.update_one({"_id": document["_id"]}, {"$set": changes})
            assert result.matched_count == 1
            gate.release.set()
            with pytest.raises(SessionRevoked):
                await asyncio.wait_for(task, timeout=8)
            stored = await collection.find_one({"_id": document["_id"]})
            assert stored is not None
            for key, value in changes.items():
                assert stored[key] == value
        finally:
            gate.release.set()
            if task is not None and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            await client.drop_database(db.name)
            client.close()

    asyncio.run(scenario())
