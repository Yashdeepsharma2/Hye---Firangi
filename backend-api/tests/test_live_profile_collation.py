"""Disposable-replica collation races; not a production migration audit."""
import asyncio
import os
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.collation import Collation
from pymongo.write_concern import WriteConcern

from app.core.active_session import ActiveSessionGuard, SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from app.services.user_profile import UserProfileService
from test_active_session import active_record, token_for
from test_live_session_guard_interleavings import GatedDatabase, TouchGate
from test_login import SECRET
from test_session_cleanup_guards import owner_doc, owner_token
from test_user_profile import principal

SESSION_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


async def setup_fixture(client):
    db = client["firangi_collation_" + uuid.uuid4().hex]
    # Deliberately hostile default for demonstrating the exact-comparison issue.
    await db.create_collection("users", collation=Collation(locale="en", strength=2))
    users = db.users.with_options(write_concern=WriteConcern("majority"))
    await users.create_index("email", name="users_email_unique", unique=True)
    doc = active_record()
    doc["active_session_id"] = SESSION_ID
    await users.insert_one(doc)
    return db, users, doc


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica required")
def test_profile_read_uses_binary_matching_despite_case_insensitive_collection():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = None
        try:
            db, users, doc = await setup_fixture(client)
            session = principal(doc)
            service = UserProfileService(db)
            assert (await service.read(session))["name"] == doc["name"]
            await users.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID.upper()}})
            # Demonstrate that an unqualified query would match the wrong case.
            assert await users.find_one({"_id": doc["_id"], "active_session_id": SESSION_ID}) is not None
            with pytest.raises(SessionRevoked):
                await service.read(session)
            await users.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID}})
            assert (await service.read(session))["name"] == doc["name"]
        finally:
            if db is not None:
                await client.drop_database(db.name)
            client.close()
    asyncio.run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica required")
def test_user_guard_touch_rejects_case_only_session_change_after_read(monkeypatch):
    monkeypatch.setattr("app.core.active_session._READ_TIMEOUT_SECONDS", 10.0)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db, task = None, None
        gate = TouchGate()
        try:
            db, users, doc = await setup_fixture(client)
            guard = ActiveSessionGuard(GatedDatabase(db, gate), secret=SecretStr(SECRET))
            task = asyncio.create_task(guard.validate(token_for(doc)))
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            await users.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID.upper()}})
            before = await users.find_one({"_id": doc["_id"]})
            assert await users.find_one({"_id": doc["_id"], "active_session_id": SESSION_ID}) is not None
            gate.release.set()
            with pytest.raises(SessionRevoked):
                await asyncio.wait_for(task, timeout=8)
            after = await users.find_one({"_id": doc["_id"]})
            assert after["active_session_id"] == SESSION_ID.upper()
            assert after["session_last_activity_at"] == before["session_last_activity_at"]
        finally:
            gate.release.set()
            if task is not None and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            if db is not None:
                await client.drop_database(db.name)
            client.close()
    asyncio.run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica required")
def test_owner_guard_touch_rejects_case_only_session_change_after_read(monkeypatch):
    monkeypatch.setattr("app.core.owner_session._READ_TIMEOUT_SECONDS", 10.0)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_owner_collation_" + uuid.uuid4().hex]
        task = None
        gate = TouchGate()
        try:
            await db.create_collection("owner_config", collation=Collation(locale="en", strength=2))
            owners = db.owner_config.with_options(write_concern=WriteConcern("majority"))
            doc = owner_doc()
            doc["active_session_id"] = SESSION_ID
            await owners.insert_one(doc)
            guard = OwnerSessionGuard(GatedDatabase(db, gate), secret=SecretStr(SECRET))
            task = asyncio.create_task(guard.validate(owner_token(doc)))
            await asyncio.wait_for(gate.arrived.wait(), timeout=8)
            await owners.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID.upper()}})
            before = await owners.find_one({"_id": doc["_id"]})
            assert await owners.find_one({"_id": doc["_id"], "active_session_id": SESSION_ID}) is not None
            gate.release.set()
            with pytest.raises(SessionRevoked):
                await asyncio.wait_for(task, timeout=8)
            after = await owners.find_one({"_id": doc["_id"]})
            assert after["active_session_id"] == SESSION_ID.upper()
            assert after["session_last_activity_at"] == before["session_last_activity_at"]
        finally:
            gate.release.set()
            if task is not None and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await client.drop_database(db.name)
            client.close()
    asyncio.run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica required")
@pytest.mark.parametrize("role", ["user", "owner"])
def test_logout_rejects_case_only_session_replacement_and_preserves_current_session(role):
    from app.services.logout import LogoutService
    from app.services.owner_logout import OwnerLogoutService

    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = None
        try:
            if role == "user":
                db, collection, doc = await setup_fixture(client)
                identity = principal(doc)
                service = LogoutService(db)
            else:
                db = client["firangi_logout_collation_" + uuid.uuid4().hex]
                await db.create_collection("owner_config", collation=Collation(locale="en", strength=2))
                collection = db.owner_config.with_options(write_concern=WriteConcern("majority"))
                doc = owner_doc()
                doc["active_session_id"] = SESSION_ID
                await collection.insert_one(doc)
                identity = await OwnerSessionGuard(db, secret=SecretStr(SECRET)).validate(owner_token(doc))
                service = OwnerLogoutService(db)
            await collection.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID.upper()}})
            before = await collection.find_one({"_id": doc["_id"]})
            assert await collection.find_one({"_id": doc["_id"], "active_session_id": SESSION_ID}) is not None
            with pytest.raises(SessionRevoked):
                await service.logout(identity)
            after = await collection.find_one({"_id": doc["_id"]})
            assert after["active_session_id"] == SESSION_ID.upper()
            assert after["session_version"] == before["session_version"]
            await collection.update_one({"_id": doc["_id"]}, {"$set": {"active_session_id": SESSION_ID}})
            await service.logout(identity)
            assert (await collection.find_one({"_id": doc["_id"]}))["active_session_id"] is None
        finally:
            if db is not None:
                await client.drop_database(db.name)
            client.close()
    asyncio.run(scenario())
