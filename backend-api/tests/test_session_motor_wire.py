"""Actual Motor session-guard commands against a scripted loopback wire server.

Not a real MongoDB, replica-set, query-semantics, or failover test.
"""
import asyncio

from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
import pytest

from app.core.active_session import ActiveSessionGuard, SessionCheckUnavailable, SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from test_active_session import active_record, token_for
from test_login import SECRET
from test_session_cleanup_guards import owner_doc, owner_token


@pytest.mark.parametrize("role", ["user", "owner"])
@pytest.mark.parametrize("case", ["valid", "read_missing", "read_error", "touch_missing", "touch_error"])
def test_session_guard_uses_motor_read_and_touch_commands(role, case):
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False, tz_aware=True,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        doc = active_record() if role == "user" else owner_doc()
        token = token_for(doc) if role == "user" else owner_token(doc)
        collection = "users" if role == "user" else "owner_config"
        guard = (ActiveSessionGuard if role == "user" else OwnerSessionGuard)(client["test_fake"], secret=SecretStr(SECRET))
        task = asyncio.create_task(guard.validate(token))
        try:
            read = await asyncio.to_thread(server.receives, timeout=5)
            assert read.command_name == "find" and read.doc["find"] == collection
            assert read.doc["readConcern"]["level"] == "linearizable"
            assert read.doc["hint"] == ("users_email_unique" if role == "user" else "_id_")
            assert read.doc["maxTimeMS"] == 2000
            assert "$$NOW" in str(read.doc["filter"]["$expr"])
            if case == "read_error":
                read.reply({"ok": 0, "code": 13, "errmsg": "private database error"})
                with pytest.raises(SessionCheckUnavailable) as error:
                    await asyncio.wait_for(task, timeout=3)
                assert "private" not in str(error.value)
                return
            batch = [] if case == "read_missing" else [doc]
            read.reply({"ok": 1, "cursor": {"id": 0, "ns": f"test_fake.{collection}", "firstBatch": batch}})
            if case == "read_missing":
                with pytest.raises(SessionRevoked): await asyncio.wait_for(task, timeout=3)
                return
            touch = await asyncio.to_thread(server.receives, timeout=5)
            assert touch.command_name == "findAndModify" and touch.doc["findAndModify"] == collection
            assert touch.doc["writeConcern"]["w"] == "majority" and touch.doc["maxTimeMS"] == 2000
            if role == "user":
                assert touch.doc["collation"] == {"locale": "simple"}
            assert touch.doc["query"]["active_session_id"] == doc["active_session_id"]
            assert touch.doc["query"]["session_version"] == doc["session_version"]
            assert "$$NOW" in str(touch.doc["query"]["$expr"])
            assert touch.doc["update"] == {"$currentDate": {"session_last_activity_at": True}}
            if case == "touch_error":
                touch.reply({"ok": 0, "code": 13, "errmsg": "private database error"})
                with pytest.raises(SessionCheckUnavailable) as error:
                    await asyncio.wait_for(task, timeout=3)
                assert "private" not in str(error.value)
            elif case == "touch_missing":
                touch.reply({"ok": 1, "lastErrorObject": {"n": 0}, "value": None})
                with pytest.raises(SessionRevoked): await asyncio.wait_for(task, timeout=3)
            else:
                touch.reply({"ok": 1, "lastErrorObject": {"n": 1}, "value": doc})
                principal = await asyncio.wait_for(task, timeout=3)
                assert principal.session_id == doc["active_session_id"]
                assert principal.session_version == doc["session_version"]
        finally:
            if not task.done():
                task.cancel()
                try: await task
                except asyncio.CancelledError: pass
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()
