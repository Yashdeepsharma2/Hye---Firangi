"""User logout uses the actual Motor driver against a scripted wire server.

This does not emulate MongoDB query semantics, transactions, TTL or failover.
"""
import asyncio
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient
import pytest

from app.core.active_session import ActiveSession, SessionRevoked
from app.services.logout import LogoutService, LogoutUnavailable


@pytest.mark.parametrize("reply,expected", [
    ({"ok": 1, "n": 1, "nModified": 1}, None),
    ({"ok": 1, "n": 0, "nModified": 0}, SessionRevoked),
    ({"ok": 1, "n": 1, "nModified": 0}, LogoutUnavailable),
    ({"ok": 1, "n": 1, "nModified": 1,
      "writeConcernError": {"code": 64, "errmsg": "private wire error"}}, LogoutUnavailable),
])
def test_user_logout_driver_command_and_responses(reply, expected):
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        now = datetime.now(timezone.utc)
        session = ActiveSession(user_id=ObjectId(), email="user@example.com", session_id="synthetic-session",
                                session_version=3, session_expires_at=now + timedelta(minutes=5),
                                token_expires_at=now + timedelta(minutes=5))
        task = asyncio.create_task(LogoutService(client["test_fake"]).logout(session))
        try:
            request = await asyncio.to_thread(server.receives, timeout=5)
            assert request.command_name == "update"
            command = request.doc
            assert command["update"] == "users" and command["writeConcern"]["w"] == "majority"
            assert "maxTimeMS" not in command
            update = command["updates"][0]
            assert update["collation"] == {"locale": "simple"}
            assert update["q"]["_id"] == session.user_id and update["q"]["email_verified"] is True
            assert update["q"]["is_banned"] is False and update["q"]["session_version"] == 3
            assert update["q"]["active_session_id"] == "synthetic-session" and "$$NOW" in str(update["q"]["$expr"])
            assert update["u"]["$inc"] == {"session_version": 1}
            assert all(update["u"]["$set"][key] is None for key in ("active_session_id", "session_expires_at", "session_last_activity_at"))
            request.reply(reply)
            if expected is None:
                assert await asyncio.wait_for(task, timeout=3) is None
            else:
                with pytest.raises(expected) as error:
                    await asyncio.wait_for(task, timeout=3)
                assert "private wire error" not in str(error.value)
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
