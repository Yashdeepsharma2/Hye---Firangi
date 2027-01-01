"""Actual Motor driver over a simulated MongoDB wire server, not a replica set."""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.active_session import SessionRevoked
from app.core.owner_session import ActiveOwner
from app.services.owner_logout import OwnerLogoutService, OwnerLogoutUnavailable


@pytest.mark.parametrize("reply,expected", [
    ({"ok": 1, "n": 1, "nModified": 1}, None),
    ({"ok": 1, "n": 0, "nModified": 0}, SessionRevoked),
    ({"ok": 1, "n": 1, "nModified": 0}, OwnerLogoutUnavailable),
    ({"ok": 0, "code": 91, "errmsg": "private internal error"}, OwnerLogoutUnavailable),
    ({"ok": 1, "n": 1, "nModified": 1, "writeConcernError": {"code": 64, "errmsg": "private internal error"}}, OwnerLogoutUnavailable),
])
def test_owner_logout_actual_motor_update_command_over_simulated_wire(reply, expected):
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        owner = ActiveOwner(email="owner@example.com", session_id="synthetic-session", session_version=2,
                            token_expires_at=datetime.now(timezone.utc) + timedelta(minutes=5))
        task = asyncio.create_task(OwnerLogoutService(client["test_fake"]).logout(owner))
        try:
            request = await asyncio.to_thread(server.receives, timeout=5)
            assert request.command_name == "update"
            command = request.doc
            assert command["update"] == "owner_config"
            assert command["writeConcern"]["w"] == "majority"
            assert "maxTimeMS" not in command  # update_one has no such keyword; deadline is client-side.
            assert len(command["updates"]) == 1
            update = command["updates"][0]
            assert update["collation"] == {"locale": "simple"}
            assert update["q"]["_id"] == "primary" and update["q"]["session_version"] == 2
            assert update["q"]["active_session_id"] == "synthetic-session"
            assert "$$NOW" in str(update["q"]["$expr"])
            assert update["u"]["$inc"] == {"session_version": 1}
            assert update["u"]["$set"]["active_session_id"] is None
            request.reply(reply)
            if expected is None:
                assert await asyncio.wait_for(task, timeout=3) is None
            else:
                with pytest.raises(expected) as error:
                    await asyncio.wait_for(task, timeout=3)
                assert "private internal error" not in str(error.value)
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()


def test_owner_logout_deadline_can_pass_before_simulated_server_reply(monkeypatch):
    import app.services.owner_logout as module
    monkeypatch.setattr(module, "_WRITE_TIMEOUT_SECONDS", 2.0)
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False,
                                    serverSelectionTimeoutMS=1000, connectTimeoutMS=1000)
        owner = ActiveOwner(email="owner@example.com", session_id="synthetic-session", session_version=2,
                            token_expires_at=datetime.now(timezone.utc) + timedelta(minutes=5))
        task = asyncio.create_task(OwnerLogoutService(client["test_fake"]).logout(owner))
        try:
            request = await asyncio.to_thread(server.receives, timeout=3)
            assert request.command_name == "update"
            with pytest.raises(OwnerLogoutUnavailable):
                await asyncio.wait_for(task, timeout=3)
            # Scripted server responds after caller's deadline: no claim is made
            # that the operation did or did not commit on an actual server.
            try:
                request.reply({"ok": 1, "n": 1, "nModified": 1})
            except OSError:
                # The driver may already have closed its connection.
                pass
            with pytest.raises(AssertionError):
                await asyncio.to_thread(server.receives, timeout=0.3)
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
