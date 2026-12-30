"""Session transfer transaction/HTTP tests, plus optional live replica-set coverage."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.rate_limiter import Decision
from app.core.security import create_access_token, verify_access_token, verify_verification_value
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import TransferConfirmRequest, TransferStartRequest
from app.models.email_otp import EmailOTP
from app.models.user import User
from app.services.login import InvalidCredentials, LoginUnavailable
from app.services.session_transfer import SessionTransferService, TransferUnavailable
from test_login import EMAIL, PASSWORD, SECRET, user_record
from test_signup_verification import FakeDB, FakeQueue, run

CODE = "654321"


def active_db(expiry_seconds=1800):
    db = FakeDB()
    doc = user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                      session_expires_at=datetime.now(timezone.utc) + timedelta(seconds=expiry_seconds),
                      session_phone_label="My phone", session_started_at=datetime.now(timezone.utc))
    db.docs = {"users": [doc], "email_otps": []}
    return db


def snapshot(db):
    return User.model_validate(copy.deepcopy(db.docs["users"][0]))


def service(db, queue=None):
    return SessionTransferService(db, queue, secret=SecretStr(SECRET))


def test_start_and_confirm_transfers_once_and_queues_alert(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        original = snapshot(db)
        old_token = create_access_token(email=EMAIL, role="user", session_id=original.active_session_id,
                                        session_version=original.session_version, secret=SECRET)
        svc = service(db, queue)
        await svc.start(original)
        record = db.docs["email_otps"][0]
        assert record["purpose"] == "session_transfer" and record["user_id"] == str(original.id)
        assert record["bound_session_id"] == original.active_session_id and record["bound_session_version"] == 3
        assert record["transfer_generation"] == db.docs["users"][0]["transfer_otp_generation"] == 1
        assert record["expires_at"] <= original.session_expires_at
        assert record["expires_at"] - record["created_at"] <= timedelta(minutes=10)
        assert verify_verification_value(CODE, record["otp_hash"], secret=SECRET, purpose="session_transfer", subject=EMAIL)
        stored_model = EmailOTP.model_validate(record)
        assert CODE not in repr(stored_model) and original.active_session_id not in repr(stored_model)
        assert "bound_session_id" not in stored_model.model_dump() and "otp_hash" not in stored_model.model_dump()
        assert queue.jobs[0]["template"] == "session_transfer_otp" and queue.jobs[0]["values"]["otp"] == CODE
        token = await svc.confirm(snapshot(db), otp=CODE, phone_label="Android phone")
        claims, changed = verify_access_token(token, secret=SECRET), db.docs["users"][0]
        assert claims["session_version"] == changed["session_version"] == 4
        assert claims["session_id"] == changed["active_session_id"] != original.active_session_id
        assert changed["session_phone_label"] == "Android phone" and changed["session_started_at"].tzinfo
        assert record["used_at"] is not None and record["attempts"] == 1
        assert queue.jobs[1]["template"] == "session_transfer_alert" and CODE not in repr(queue.jobs[1])
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone") is None
        # Signature verification alone cannot revoke the old token; Phase 16 is needed.
        assert verify_access_token(old_token, secret=SECRET)["session_version"] == 3
    run(scenario())


def test_five_attempt_limit_and_fifth_correct_succeeds(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        for _ in range(4):
            assert await svc.confirm(snapshot(db), otp="111111", phone_label="My phone") is None
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone")
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        for _ in range(5):
            assert await svc.confirm(snapshot(db), otp="111111", phone_label="My phone") is None
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone") is None
        assert db.docs["email_otps"][0]["attempts"] == 5 and db.docs["users"][0]["session_version"] == 3
    run(scenario())


def test_concurrent_start_cooldown_and_confirm_single_success(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        user = snapshot(db)
        await asyncio.gather(*(svc.start(user) for _ in range(8)))
        assert len(queue.jobs) == 1 and len(db.docs["email_otps"]) == 1
        results = await asyncio.gather(*(svc.confirm(snapshot(db), otp=CODE, phone_label="Other phone") for _ in range(8)))
        assert sum(value is not None for value in results) == 1
        assert db.docs["users"][0]["session_version"] == 4 and len(queue.jobs) == 2
    run(scenario())


def test_resend_invalidates_older_generation_even_after_new_ttl_deleted(monkeypatch):
    values = iter(["123456", CODE])
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: next(values))
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        db.docs["users"][0]["transfer_otp_sent_at"] -= timedelta(seconds=61)
        await svc.start(snapshot(db))
        assert len(queue.jobs) == 2 and db.docs["users"][0]["transfer_otp_generation"] == 2
        assert await svc.confirm(snapshot(db), otp="123456", phone_label="My phone") is None
        db.docs["email_otps"].pop()  # Newest TTL-deleted record never reactivates old generation.
        assert await svc.confirm(snapshot(db), otp="123456", phone_label="My phone") is None
    run(scenario())


@pytest.mark.parametrize("change", ["session", "password", "banned", "expired", "generation", "purpose", "user_id", "used"])
def test_stale_bound_session_and_invalid_state_fail_closed(change, monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        prior = snapshot(db)
        user, record = db.docs["users"][0], db.docs["email_otps"][0]
        if change == "session":
            user.update(active_session_id=str(uuid.uuid4()), session_version=4)
        elif change == "password":
            user["password_hash"] = "$argon2id$v=19$some-other-hash"
        elif change == "banned":
            user["is_banned"] = True
        elif change == "expired":
            user["session_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        elif change == "generation":
            user["transfer_otp_generation"] += 1
        elif change == "purpose":
            record["purpose"] = "signup"
        elif change == "user_id":
            record["user_id"] = "000000000000000000000000"
        else:
            record["used_at"] = datetime.now(timezone.utc)
        assert await svc.confirm(prior, otp=CODE, phone_label="My phone") is None
        assert user["session_version"] in (3, 4) and len(queue.jobs) == 1
    run(scenario())


def test_expiry_is_capped_by_old_session(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(expiry_seconds=120), FakeQueue()
        user = snapshot(db)
        await service(db, queue).start(user)
        assert db.docs["email_otps"][0]["expires_at"] == user.session_expires_at
        assert queue.jobs[0]["expires_at"] == user.session_expires_at
    run(scenario())


def test_expired_or_missing_session_cannot_start(monkeypatch):
    async def scenario():
        for kind in ("expired", "missing"):
            db, queue = active_db(expiry_seconds=-1 if kind == "expired" else 1800), FakeQueue()
            if kind == "missing":
                db.docs["users"][0].update(active_session_id=None, session_expires_at=None)
            await service(db, queue).start(snapshot(db))
            assert not queue.jobs and not db.docs["email_otps"]
    run(scenario())


def test_queue_failure_and_uncertain_commit_never_issue_token(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue(failure=True)
        with pytest.raises(TransferUnavailable):
            await service(db, queue).start(snapshot(db))
        assert db.docs["users"][0]["transfer_otp_generation"] == 1 and len(db.docs["email_otps"]) == 1
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        db.unknown_commit = True
        with pytest.raises(TransferUnavailable):
            await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone")
        assert db.docs["users"][0]["session_version"] == 4 and len(queue.jobs) == 1
        # An uncertain commit may have succeeded without a returned token or alert.
    run(scenario())


def test_failed_user_transition_rolls_back_otp_and_alert_failure_is_nonfatal(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        db.user_update_fails = True
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone") is None
        assert db.docs["email_otps"][0]["used_at"] is None and db.docs["email_otps"][0]["attempts"] == 0
        db.user_update_fails = False
        queue.failure = True
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone")
        assert db.docs["users"][0]["session_version"] == 4
    run(scenario())


def test_invalid_models_rejected():
    assert TransferStartRequest(email="TEST@EXAMPLE.COM", password=PASSWORD).email == EMAIL
    for args in ({"otp": "12345"}, {"otp": "１２３４５６"}, {"otp": CODE, "phone_label": "device-123"}):
        with pytest.raises(ValidationError):
            TransferConfirmRequest(email=EMAIL, password=PASSWORD, **args)
    with pytest.raises(ValidationError):
        TransferStartRequest(email=EMAIL, password=PASSWORD, extra="not allowed")


class FakeLimiter:
    def __init__(self):
        self.calls, self.deny = [], None
    async def check(self, action, *, ip, email):
        self.calls.append(action)
        return Decision(action != self.deny, 9)


class FakeLogin:
    def __init__(self, user):
        self.user, self.mode, self.calls = user, "ok", 0
    async def authenticate(self, *, email, password):
        self.calls += 1
        if self.mode == "invalid":
            raise InvalidCredentials()
        if self.mode == "error":
            raise LoginUnavailable("private")
        return self.user


class FakeTransfer:
    def __init__(self):
        self.starts, self.confirms, self.mode = 0, 0, "ok"
    async def start(self, user):
        self.starts += 1
        if self.mode == "error":
            raise TransferUnavailable("private")
    async def confirm(self, user, *, otp, phone_label):
        self.confirms += 1
        if self.mode == "error":
            raise TransferUnavailable("private")
        return None if self.mode == "invalid" else "private-token"


def test_http_guards_authentication_and_responses():
    app = create_app(Settings(_env_file=None))
    limiter, login, transfer = FakeLimiter(), FakeLogin(snapshot(active_db())), FakeTransfer()
    app.state.rate_limiter, app.state.login_service, app.state.session_transfer = limiter, login, transfer
    client = TestClient(app, client=("127.0.0.1", 1234))
    body = {"email": "TEST@EXAMPLE.COM", "password": PASSWORD}
    result = client.post("/auth/session/transfer/request", json=body)
    assert result.status_code == 202 and limiter.calls == ["login", "otp_send"] and transfer.starts == 1
    limiter.calls.clear()
    result = client.post("/auth/session/transfer/confirm", json={**body, "otp": CODE, "phone_label": "My phone"})
    assert result.status_code == 200 and result.json()["access_token"] == "private-token"
    assert result.headers["cache-control"] == "no-store" and limiter.calls == ["login", "otp_verify"]
    limiter.calls.clear()
    login.mode = "invalid"
    result = client.post("/auth/session/transfer/request", json=body)
    assert result.status_code == 401 and result.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert limiter.calls == ["login"] and transfer.starts == 1
    login.mode, limiter.deny = "ok", "otp_verify"
    result = client.post("/auth/session/transfer/confirm", json={**body, "otp": CODE})
    assert result.status_code == 429 and result.headers["retry-after"] == "9" and transfer.confirms == 1
    limiter.deny, transfer.mode = None, "invalid"
    result = client.post("/auth/session/transfer/confirm", json={**body, "otp": CODE})
    assert result.status_code == 400 and result.json()["error"]["code"] == "INVALID_TRANSFER_OTP" and CODE not in result.text
    transfer.mode = "error"
    result = client.post("/auth/session/transfer/request", json=body)
    assert result.status_code == 503 and "private" not in result.text
    app.state.session_transfer = None
    assert client.post("/auth/session/transfer/request", json=body).status_code == 503
    assert client.post("/auth/session/transfer/confirm", json={**body, "otp": "bad"}).status_code == 422


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="MONGO_REPLICA_TEST_URI is not configured")
def test_live_replica_concurrent_transfer(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_transfer_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await create_indexes(db)
            original = active_db().docs["users"][0]
            await db.users.insert_one(original)
            queue = FakeQueue()
            svc = service(db, queue)
            await svc.start(User.model_validate(original))
            current = User.model_validate(await db.users.find_one({"_id": original["_id"]}))
            tokens = await asyncio.gather(*(svc.confirm(current, otp=CODE, phone_label="My phone") for _ in range(5)))
            assert sum(token is not None for token in tokens) == 1
            user = await db.users.find_one({"_id": original["_id"]})
            assert user["session_version"] == 4 and user["active_session_id"] != original["active_session_id"]
            assert len(queue.jobs) == 2
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_full_http_flow_checks_password_before_otp_work(monkeypatch):
    from app.services.login import LoginService
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    db, queue = active_db(), FakeQueue()
    app = create_app(Settings(_env_file=None))
    app.state.rate_limiter = FakeLimiter()
    app.state.login_service = LoginService(db, secret=SecretStr(SECRET))
    app.state.session_transfer = service(db, queue)
    client = TestClient(app, client=("127.0.0.1", 1234))
    wrong = {"email": EMAIL, "password": "wrong"}
    correct = {"email": EMAIL, "password": PASSWORD}
    assert client.post("/auth/session/transfer/request", json=wrong).status_code == 401
    assert not queue.jobs and not db.docs["email_otps"]
    assert client.post("/auth/session/transfer/request", json=correct).status_code == 202
    assert client.post("/auth/session/transfer/confirm", json={**wrong, "otp": CODE}).status_code == 401
    assert db.docs["email_otps"][0]["attempts"] == 0
    result = client.post("/auth/session/transfer/confirm", json={**correct, "otp": CODE, "phone_label": "Android phone"})
    assert result.status_code == 200 and verify_access_token(result.json()["access_token"], secret=SECRET)["session_version"] == 4
    assert len(queue.jobs) == 2
    run(app.state.login_service.close())


def test_code_collision_redraw_and_bound_record_privacy(monkeypatch):
    candidates = iter([CODE, CODE, "123456"])
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: next(candidates))
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        db.docs["users"][0]["transfer_otp_sent_at"] -= timedelta(seconds=61)
        await svc.start(snapshot(db))
        assert [job["values"]["otp"] for job in queue.jobs] == [CODE, "123456"]
        otp_record = EmailOTP.model_validate(db.docs["email_otps"][0])
        assert otp_record.to_mongo()["bound_session_id"] == snapshot(db).active_session_id
        assert "bound_session_id" not in otp_record.model_dump()
    run(scenario())


def test_cancellation_after_code_insert_rolls_back(monkeypatch):
    from test_signup_verification import FakeCollection
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        inserted = asyncio.Event()
        old_insert = FakeCollection.insert_one
        async def blocking_insert(self, doc, *, session):
            await old_insert(self, doc, session=session)
            inserted.set()
            await asyncio.Event().wait()
        monkeypatch.setattr(FakeCollection, "insert_one", blocking_insert)
        task = asyncio.create_task(service(db, queue).start(snapshot(db)))
        await asyncio.wait_for(inserted.wait(), timeout=2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not db.docs["email_otps"] and db.docs["users"][0]["transfer_otp_generation"] == 0
        assert not queue.jobs
    run(scenario())


def test_confirm_can_complete_if_alert_queue_unavailable(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        await service(db, queue).start(snapshot(db))
        assert await service(db, None).confirm(snapshot(db), otp=CODE, phone_label="My phone")
        assert db.docs["users"][0]["session_version"] == 4 and len(queue.jobs) == 1
    run(scenario())


def test_expired_transfer_otp_not_consumed(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        otp = db.docs["email_otps"][0]
        otp["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=20)
        otp["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone") is None
        assert otp["attempts"] == 0 and db.docs["users"][0]["session_version"] == 3
    run(scenario())


def test_start_unknown_commit_or_insert_failure_is_not_retried(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        db.insert_fails = True
        with pytest.raises(TransferUnavailable):
            await service(db, queue).start(snapshot(db))
        assert not db.docs["email_otps"] and db.docs["users"][0]["transfer_otp_generation"] == 0
        db.insert_fails, db.unknown_commit = False, True
        with pytest.raises(TransferUnavailable):
            await service(db, queue).start(snapshot(db))
        assert not queue.jobs and db.docs["users"][0]["transfer_otp_generation"] == 1
    run(scenario())


def test_alert_template_and_lifespan_without_smtp(monkeypatch):
    from app.services.brevo_smtp import render_message
    from app.services.login import LoginService
    msg = render_message(sender="sender@example.com", recipient=EMAIL, template="session_transfer_alert",
                         values={"name": "<Asha>", "phone_label": "My phone"})
    assert "&lt;Asha&gt;" in msg.get_body(preferencelist=("html",)).get_content()
    class Mongo:
        def __init__(self, uri):
            self.db = None
        async def connect(self):
            self.db = active_db()
        def close(self):
            self.db = None
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.RateLimiter", lambda db, secret: object())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET,
                              brevo_smtp_user="", brevo_smtp_pass="", brevo_sender_email=""))
    with TestClient(app):
        assert isinstance(app.state.session_transfer, SessionTransferService)
        assert isinstance(app.state.login_service, LoginService)
        assert app.state.mail_queue is None
    assert app.state.session_transfer is None


@pytest.mark.parametrize("order", ["new_challenge_first", "confirm_first"])
def test_competing_new_challenge_and_confirmation_are_consistent(order, monkeypatch):
    values = iter(["123456", CODE])
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: next(values))
    async def scenario():
        db, queue = active_db(), FakeQueue()
        svc = service(db, queue)
        await svc.start(snapshot(db))
        db.docs["users"][0]["transfer_otp_sent_at"] -= timedelta(seconds=61)
        user = snapshot(db)
        calls = (svc.start(user), svc.confirm(user, otp="123456", phone_label="My phone"))
        if order == "confirm_first":
            calls = calls[::-1]
        result = await asyncio.gather(*calls)
        token = result[1] if order == "new_challenge_first" else result[0]
        if token:
            assert db.docs["users"][0]["session_version"] == 4
            assert [job["template"] for job in queue.jobs] == ["session_transfer_otp", "session_transfer_alert"]
        else:
            assert db.docs["users"][0]["transfer_otp_generation"] == 2
            assert await svc.confirm(snapshot(db), otp=CODE, phone_label="My phone")
    run(scenario())
