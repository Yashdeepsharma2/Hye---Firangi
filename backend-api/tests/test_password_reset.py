"""Password reset mocked transaction tests; optional isolated live MongoDB test."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.security import hash_password, verify_password
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import PasswordResetConfirmRequest
from app.services.password_reset import PasswordResetService, ResetUnavailable
from test_login import EMAIL, PASSWORD, SECRET, user_record
from test_session_transfer import FakeLimiter
from test_signup_verification import FakeDB, FakeQueue, run

CODE = "123456"
NEW = "new password 1234"


def db_with_user():
    db = FakeDB()
    db.docs = {"users": [user_record(active_session_id=str(uuid.uuid4()), session_version=3,
        session_expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        session_started_at=datetime.now(timezone.utc), session_phone_label="My phone")], "email_otps": []}
    return db


def svc(db, queue):
    return PasswordResetService(db, queue, secret=SecretStr(SECRET))


def test_success_password_session_and_single_use(monkeypatch):
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = db_with_user(), FakeQueue()
        service = svc(db, queue)
        old = db.docs["users"][0].copy()
        await service.request(email=EMAIL)
        assert queue.jobs[0]["template"] == "password_reset_otp"
        assert queue.jobs[0]["values"]["otp"] == CODE
        record = db.docs["email_otps"][0]
        assert CODE not in repr(record) and record["reset_generation"] == 1
        assert await service.confirm(email=EMAIL, otp="999999", new_password=NEW) is False
        assert await service.confirm(email=EMAIL, otp=CODE, new_password=NEW) is True
        user = db.docs["users"][0]
        assert user["session_version"] == old["session_version"] + 1
        assert all(user[key] is None for key in ("active_session_id", "session_expires_at", "session_started_at", "session_phone_label"))
        assert verify_password(NEW, user["password_hash"]) and not verify_password(PASSWORD, user["password_hash"])
        assert record["used_at"] and record["attempts"] == 2
        assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        await service.close()
    run(scenario())


def test_attempts_expiry_cooldown_and_generation(monkeypatch):
    values = iter([CODE, "987654"])
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: next(values))
    async def scenario():
        db, queue = db_with_user(), FakeQueue()
        service = svc(db, queue)
        await service.request(email=EMAIL)
        await service.request(email=EMAIL)
        assert len(queue.jobs) == 1
        for _ in range(5):
            assert not await service.confirm(email=EMAIL, otp="000000", new_password=NEW)
        assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        db.docs["users"][0]["reset_otp_sent_at"] -= timedelta(seconds=61)
        await service.request(email=EMAIL)
        assert len(queue.jobs) == 2
        assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        db.docs["email_otps"][-1]["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=11)
        db.docs["email_otps"][-1]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        assert not await service.confirm(email=EMAIL, otp="987654", new_password=NEW)
        db.docs["email_otps"].pop()
        assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        await service.close()
    run(scenario())


def test_concurrent_confirm_and_rollback(monkeypatch):
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = db_with_user(), FakeQueue()
        service = svc(db, queue)
        # Skip expensive work here to test transaction serialization, not pool saturation.
        async def fake_hash(password): return hash_password(password)
        service._hashers.hash = fake_hash
        await service.request(email=EMAIL)
        db.user_update_fails = True
        assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        assert db.docs["email_otps"][0]["attempts"] == 0
        db.user_update_fails = False
        results = await asyncio.gather(*(service.confirm(email=EMAIL, otp=CODE, new_password=NEW) for _ in range(5)))
        assert sum(results) == 1 and db.docs["users"][0]["session_version"] == 4
        await service.close()
    run(scenario())


def test_noop_eligibility_and_unknown_commit(monkeypatch):
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = db_with_user(), FakeQueue()
        service = svc(db, queue)
        await service.request(email="missing@example.com")
        db.docs["users"][0]["is_banned"] = True
        await service.request(email=EMAIL)
        assert not queue.jobs
        db.docs["users"][0]["is_banned"] = False
        await service.request(email=EMAIL)
        db.unknown_commit = True
        with pytest.raises(ResetUnavailable):
            await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        assert db.docs["users"][0]["session_version"] == 4
        await service.close()
    run(scenario())


def test_queue_failure_after_commit(monkeypatch):
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    async def scenario():
        db = db_with_user()
        service = svc(db, FakeQueue(failure=True))
        with pytest.raises(ResetUnavailable):
            await service.request(email=EMAIL)
        assert len(db.docs["email_otps"]) == 1 and db.docs["users"][0]["reset_otp_generation"] == 1
        await service.close()
    run(scenario())


def test_schema_and_http():
    for password in ("short", "x" * 1025):
        with pytest.raises(ValidationError):
            PasswordResetConfirmRequest(email=EMAIL, otp=CODE, new_password=password)
    with pytest.raises(ValidationError):
        PasswordResetConfirmRequest(email=EMAIL, otp="１２３４５６", new_password=NEW)
    app = create_app(Settings())
    app.state.rate_limiter = FakeLimiter()
    class FakeService:
        async def request(self, *, email): pass
        async def confirm(self, *, email, otp, new_password): return otp == CODE
    app.state.password_reset = FakeService()
    client = TestClient(app, client=("127.0.0.1", 1234))
    result = client.post("/auth/password/reset/request", json={"email": EMAIL})
    assert result.status_code == 202
    payload = {"email": EMAIL, "otp": CODE, "new_password": NEW}
    result = client.post("/auth/password/reset/confirm", json=payload)
    assert result.status_code == 204 and result.headers["cache-control"] == "no-store"
    payload["otp"] = "999999"
    result = client.post("/auth/password/reset/confirm", json=payload)
    assert result.status_code == 400 and result.json()["error"]["code"] == "INVALID_RESET_OTP"
    assert app.state.rate_limiter.calls == ["otp_send", "otp_verify", "otp_verify"]


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
def test_live_replica_set_reset(monkeypatch):
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=5000)
        db = client["firangi_reset_test_" + uuid.uuid4().hex]
        try:
            await create_indexes(db)
            user = db_with_user().docs["users"][0]
            await db.users.insert_one(user)
            from app.core.active_session import ActiveSessionGuard, SessionRevoked
            from test_active_session import token_for
            guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            old_token = token_for(user)
            await guard.validate(old_token)
            queue = FakeQueue()
            service = svc(db, queue)
            await service.request(email=EMAIL)
            assert await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
            current = await db.users.find_one({"_id": user["_id"]})
            assert current["session_version"] == 4 and current["active_session_id"] is None
            assert verify_password(NEW, current["password_hash"])
            with pytest.raises(SessionRevoked):
                await guard.validate(old_token)
            assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
            assert (await db.users.find_one({"_id": user["_id"]}))["session_version"] == 4
            await service.close()
        finally:
            await client.drop_database(db.name)
            client.close()
    run(scenario())


def test_reset_revokes_guard_and_stale_transfer_then_allows_new_login(monkeypatch):
    from app.core.active_session import SessionRevoked
    from app.core.security import verify_access_token
    from app.services.login import InvalidCredentials, LoginService, LoginUnavailable
    from app.services.session_transfer import SessionTransferService
    from test_active_session import GuardDB, guard, token_for
    from test_login import FakeDB as LoginDB
    from test_session_transfer import snapshot

    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: "654321")
    async def scenario():
        db, queue = db_with_user(), FakeQueue()
        old = snapshot(db)
        token = token_for(db.docs["users"][0])
        checker = guard(GuardDB(lambda: db.docs["users"]))
        await checker.validate(token)
        transfer = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await transfer.start(old)
        service = svc(db, queue)
        await service.request(email=EMAIL)
        assert await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
        with pytest.raises(SessionRevoked):
            await checker.validate(token)
        assert await transfer.confirm(old, otp="654321", phone_label="My phone") is None
        # Even if password verification completed before reset, the old hash and
        # version cannot satisfy login's compare-and-set after reset.
        login_db = LoginDB(db.docs["users"])
        login = LoginService(login_db, secret=SecretStr(SECRET))
        authenticate = login.authenticate
        async def stale_auth(**kwargs): return old
        login.authenticate = stale_auth
        with pytest.raises(LoginUnavailable):
            await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        login.authenticate = authenticate
        with pytest.raises(InvalidCredentials):
            await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        fresh = await login.login(email=EMAIL, password=NEW, phone_label="My phone")
        assert verify_access_token(fresh, secret=SECRET)["session_version"] == 5
        await login.close()
        await service.close()
    run(scenario())
