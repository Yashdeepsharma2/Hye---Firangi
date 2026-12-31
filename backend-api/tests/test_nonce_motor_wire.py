"""Actual Motor write concern on a scripted server; not a replica or failover proof."""
import asyncio
import hashlib

import pytest
from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import PyMongoError

from app.core.security import consume_nonce, issue_nonce


@pytest.mark.parametrize("operation,with_error", [("issue", False), ("issue", True),
                                                   ("consume", False), ("consume", True)])
def test_nonce_operations_send_majority_and_never_report_write_concern_error_as_success(operation, with_error):
    server = MockupDB(auto_ismaster={"ok": 1, "ismaster": True, "isWritablePrimary": True,
                                     "minWireVersion": 0, "maxWireVersion": 17})
    server.run()
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, retryWrites=False,
                                    serverSelectionTimeoutMS=1500, connectTimeoutMS=1500)
        nonce = "A" * 43
        task = asyncio.create_task(issue_nonce(client.test) if operation == "issue" else consume_nonce(client.test, nonce))
        try:
            request = await asyncio.to_thread(server.receives, timeout=5)
            assert request.doc["writeConcern"]["w"] == "majority"
            if operation == "issue":
                assert request.command_name == "insert" and request.doc["insert"] == "security_nonces"
                saved = request.doc["documents"][0]
                assert len(saved["_id"]) == 64 and "created_at" in saved and "expires_at" in saved
                reply = {"ok": 1, "n": 1}
            else:
                assert request.command_name == "findAndModify" and request.doc["remove"] is True
                assert request.doc["query"]["_id"] == hashlib.sha256(nonce.encode("ascii")).hexdigest()
                assert "$gt" in request.doc["query"]["expires_at"]
                reply = {"ok": 1, "lastErrorObject": {"n": 1}, "value": {"_id": "synthetic"}}
            if with_error:
                reply["writeConcernError"] = {"code": 64, "errmsg": "synthetic concern error"}
            request.reply(reply)
            if with_error:
                with pytest.raises(PyMongoError):
                    await asyncio.wait_for(task, 3)
            else:
                result = await asyncio.wait_for(task, 3)
                if operation == "issue":
                    assert hashlib.sha256(result.encode("ascii")).hexdigest() == saved["_id"]
                else:
                    assert result is True
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            client.close()
    try:
        asyncio.run(scenario())
    finally:
        server.stop()
