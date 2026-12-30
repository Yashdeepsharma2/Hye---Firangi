"""Actual Motor transactions with scripted wire replies, not a real MongoDB replica."""
import asyncio

from mockupdb import MockupDB
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
import pytest

from app.core.security import verify_access_token
from app.services.signup_verification import SignupVerificationService, VerificationUnavailable
from test_signup_verification import EMAIL, OTP, SECRET, records


@pytest.mark.parametrize("case", ["success", "wrong_otp", "user_conflict", "commit_error"])
def test_signup_transaction_driver_wire_contract(case):
    server = MockupDB()
    server.run()
    hello = {"ok": 1, "ismaster": True, "isWritablePrimary": True, "minWireVersion": 0,
             "maxWireVersion": 17, "logicalSessionTimeoutMinutes": 30, "setName": "rs0",
             "hosts": [server.address_string]}
    server.autoresponds("ismaster", hello)
    server.autoresponds("hello", hello)
    # endSessions has an array payload; the command-name shorthand expects 1.
    server.autoresponds(lambda request: request.ok() if request.command_name.lower() == "endsessions" else False)
    async def scenario():
        client = AsyncIOMotorClient(server.uri, directConnection=True, tz_aware=True,
                                    serverSelectionTimeoutMS=2000, connectTimeoutMS=2000, socketTimeoutMS=3000)
        user, otp = records()
        svc = SignupVerificationService(client["test_fake"], None, secret=SecretStr(SECRET))
        task = asyncio.create_task(svc.verify(email=EMAIL, otp="999999" if case == "wrong_otp" else OTP))
        async def receive(command):
            request = await asyncio.to_thread(server.receives, timeout=5)
            assert request.command_name == command
            return request
        try:
            first = await receive("find")
            assert first.doc["find"] == "users"
            assert first.doc["startTransaction"] is True and first.doc["autocommit"] is False
            assert first.doc["readConcern"]["level"] == "snapshot"
            conditions = first.doc["filter"]["$expr"]["$and"]
            assert {"$eq": [{"$type": "$email_verified"}, "bool"]} in conditions
            assert {"$eq": [{"$type": "$is_banned"}, "bool"]} in conditions
            assert {"$in": [{"$type": "$active_session_id"}, ["missing", "null"]]} in conditions
            assert {"$in": [{"$type": "$session_version"}, ["int", "long"]]} in conditions
            assert {"$eq": [{"$type": "$unverified_expires_at"}, "date"]} in conditions
            txn_id, session_id = first.doc["txnNumber"], first.doc["lsid"]
            first.reply({"ok": 1, "cursor": {"id": 0, "ns": "test_fake.users", "firstBatch": [user]}})
            second = await receive("find")
            assert second.doc["find"] == "email_otps" and second.doc["txnNumber"] == txn_id
            assert second.doc["lsid"] == session_id and second.doc["autocommit"] is False
            second.reply({"ok": 1, "cursor": {"id": 0, "ns": "test_fake.email_otps", "firstBatch": [otp]}})
            otp_update = await receive("update")
            assert otp_update.doc["update"] == "email_otps" and otp_update.doc["txnNumber"] == txn_id
            otp_command = otp_update.doc["updates"][0]
            assert otp_command["q"]["_id"] == otp["_id"] and "$$NOW" in str(otp_command["q"]["$expr"])
            assert otp_command["u"]["$inc"]["attempts"] == 1
            assert ("used_at" in otp_command["u"].get("$set", {})) == (case != "wrong_otp")
            otp_update.reply({"ok": 1, "n": 1, "nModified": 1})
            session_value = None
            if case != "wrong_otp":
                user_update = await receive("update")
                assert user_update.doc["update"] == "users" and user_update.doc["txnNumber"] == txn_id
                command = user_update.doc["updates"][0]
                assert command["q"]["_id"] == user["_id"] and command["q"]["email_verified"] is False
                assert command["q"]["$expr"]["$and"] == conditions
                assert command["u"]["$set"]["email_verified"] is True
                session_value = command["u"]["$set"]["active_session_id"]
                user_update.reply({"ok": 1, "n": 0 if case == "user_conflict" else 1,
                                   "nModified": 0 if case == "user_conflict" else 1})
            if case == "user_conflict":
                abort = await receive("abortTransaction")
                assert abort.doc["txnNumber"] == txn_id
                abort.reply({"ok": 1})
                assert await asyncio.wait_for(task, timeout=3) is None
            else:
                commit = await receive("commitTransaction")
                assert commit.doc["txnNumber"] == txn_id and commit.doc["autocommit"] is False
                assert commit.doc["writeConcern"]["w"] == "majority" and commit.doc["maxTimeMS"] == 5000
                assert not task.done(), "No token should be returned before commit is acknowledged"
                if case == "commit_error":
                    commit.reply({"ok": 0, "code": 13, "errmsg": "private commit failure"})
                    with pytest.raises(VerificationUnavailable) as error:
                        await asyncio.wait_for(task, timeout=3)
                    assert "private" not in str(error.value)
                else:
                    commit.reply({"ok": 1})
                    token = await asyncio.wait_for(task, timeout=3)
                    if case == "wrong_otp":
                        assert token is None
                    else:
                        claims = verify_access_token(token, secret=SECRET)
                        assert claims["email"] == EMAIL and claims["session_id"] == session_value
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
