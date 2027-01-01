"""Signup resend: mocked transaction/race tests and opt-in live replica-set test."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.rate_limiter import POLICIES, Decision
from app.core.security import verify_verification_value
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import SignupResendRequest
from app.services.signup_resend import ResendUnavailable, SignupResendService
from test_signup_verification import EMAIL, OTP, SECRET, FakeDB, FakeQueue, records, run, service as verifier

NEW_OTP = "654321"


def eligible(db):
    db.docs["users"][0]["signup_otp_sent_at"] = datetime.now(timezone.utc) - timedelta(seconds=61)


def make_service(db, queue):
    return SignupResendService(db, queue, secret=SecretStr(SECRET))


def test_resend_issues_new_generation_and_verification_uses_it(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        await make_service(db, queue).resend(email=EMAIL)
        user, old, new = db.docs["users"][0], *db.docs["email_otps"]
        assert user["signup_otp_generation"] == new["signup_generation"] == 1
        assert old["signup_generation"] == 0 and new["user_id"] == str(user["_id"])
        assert new["expires_at"] - new["created_at"] == timedelta(minutes=10)
        assert verify_verification_value(NEW_OTP, new["otp_hash"], secret=SECRET, purpose="signup", subject=EMAIL)
        assert NEW_OTP not in repr(new) and len(queue.jobs) == 1
        assert queue.jobs[0]["values"]["otp"] == NEW_OTP and queue.jobs[0]["expires_at"] == new["expires_at"]
        svc = verifier(db)
        assert await svc.verify(email=EMAIL, otp=OTP) is None
        assert old["attempts"] == 0 and new["attempts"] == 1
        assert await svc.verify(email=EMAIL, otp=NEW_OTP)
    run(scenario())


def test_cooldown_concurrent_requests_allow_only_one(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        svc = make_service(db, queue)
        await asyncio.gather(*(svc.resend(email=EMAIL) for _ in range(10)))
        assert len(queue.jobs) == 1 and len(db.docs["email_otps"]) == 2
        assert db.docs["users"][0]["signup_otp_generation"] == 1
        await svc.resend(email=EMAIL)
        assert len(queue.jobs) == 1
    run(scenario())


def test_initial_cooldown_uses_creation_time_for_legacy_account(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        user, otp = db.docs["users"][0], db.docs["email_otps"][0]
        # Do not inherit the module-import timestamp: a slow integration suite
        # can spend over a minute in the MongoDB TTL-monitor test before this runs.
        user["created_at"] = datetime.now(timezone.utc)
        user.pop("signup_otp_sent_at")
        user.pop("signup_otp_generation")
        otp.pop("signup_generation")
        await make_service(db, queue).resend(email=EMAIL)
        assert not queue.jobs  # Recent account creation enforces the initial cooldown.
        user["created_at"] -= timedelta(minutes=2)
        await make_service(db, queue).resend(email=EMAIL)
        assert len(queue.jobs) == 1 and user["signup_otp_generation"] == 1
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is None
    run(scenario())


def test_legacy_generation_zero_code_still_verifies():
    async def scenario():
        db = FakeDB()
        db.docs["users"][0].pop("signup_otp_generation")
        db.docs["email_otps"][0].pop("signup_generation")
        assert await verifier(db).verify(email=EMAIL, otp=OTP)
    run(scenario())


def test_old_code_never_reactivated_when_latest_ttl_deleted(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        await make_service(db, queue).resend(email=EMAIL)
        db.docs["email_otps"].pop()  # Simulate TTL deletion of the latest record.
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is None
        assert db.docs["email_otps"][0]["attempts"] == 0
    run(scenario())


@pytest.mark.parametrize("condition", ["unknown", "verified", "banned", "expired", "active", "cooldown"])
def test_ineligible_is_noop(condition):
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        user = db.docs["users"][0]
        email = EMAIL
        if condition == "unknown":
            email = "other@example.com"
        elif condition == "verified":
            user["email_verified"] = True
        elif condition == "banned":
            user["is_banned"] = True
        elif condition == "expired":
            user["unverified_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        elif condition == "active":
            user["active_session_id"] = str(uuid.uuid4())
        else:
            user["signup_otp_sent_at"] = datetime.now(timezone.utc)
        await make_service(db, queue).resend(email=email)
        assert not queue.jobs and len(db.docs["email_otps"]) == 1
        assert user["signup_otp_generation"] == 0
    run(scenario())


def test_transaction_failure_rolls_back_and_queue_failure_does_not(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        db.insert_fails = True
        before = db.docs["users"][0]["signup_otp_sent_at"]
        with pytest.raises(ResendUnavailable) as err:
            await make_service(db, queue).resend(email=EMAIL)
        assert "private" not in str(err.value) and not queue.jobs
        assert db.docs["users"][0]["signup_otp_generation"] == 0
        assert db.docs["users"][0]["signup_otp_sent_at"] == before
        db.insert_fails = False
        queue.failure = True
        with pytest.raises(ResendUnavailable):
            await make_service(db, queue).resend(email=EMAIL)
        assert db.docs["users"][0]["signup_otp_generation"] == 1 and len(db.docs["email_otps"]) == 2
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is None
    run(scenario())


def test_unknown_commit_never_queues_or_reactivates_old_code(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        db.unknown_commit = True
        with pytest.raises(ResendUnavailable):
            await make_service(db, queue).resend(email=EMAIL)
        assert not queue.jobs and db.docs["users"][0]["signup_otp_generation"] == 1
        db.unknown_commit = False
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is None
    run(scenario())


@pytest.mark.parametrize("order", ["resend_first", "verify_first"])
def test_verify_resend_race_never_both_use_old_generation(order, monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        resend = make_service(db, queue)
        verify = verifier(db)
        tasks = (resend.resend(email=EMAIL), verify.verify(email=EMAIL, otp=OTP))
        if order == "verify_first":
            tasks = tasks[::-1]
        result = await asyncio.gather(*tasks)
        token = result[1] if order == "resend_first" else result[0]
        if token is not None:
            assert db.docs["users"][0]["email_verified"] and not queue.jobs
        else:
            assert len(queue.jobs) == 1 and db.docs["users"][0]["signup_otp_generation"] == 1
            assert await verify.verify(email=EMAIL, otp=NEW_OTP)
    run(scenario())


def test_request_validation_and_hourly_policy():
    assert SignupResendRequest(email="TEST@EXAMPLE.COM").email == EMAIL
    with pytest.raises(ValidationError):
        SignupResendRequest(email=EMAIL, purpose="password_reset")
    assert POLICIES["otp_send"].email.limit == 3 and POLICIES["otp_send"].email.window_seconds == 3600


class Limiter:
    def __init__(self):
        self.calls, self.allowed = [], True
    async def check(self, action, *, ip, email):
        self.calls.append((action, email))
        return Decision(self.allowed, 10)


class RouteService:
    def __init__(self):
        self.calls, self.failure = [], False
    async def resend(self, *, email):
        self.calls.append(email)
        if self.failure:
            raise ResendUnavailable("private database failure")


def test_route_guard_generic_response_and_failures():
    app = create_app(Settings(_env_file=None))
    limiter, svc = Limiter(), RouteService()
    app.state.rate_limiter, app.state.signup_resend = limiter, svc
    client = TestClient(app, client=("127.0.0.1", 1234))
    body = {"email": "TEST@EXAMPLE.COM"}
    result = client.post("/auth/signup/resend", json=body)
    assert result.status_code == 202 and result.json() == {"message": "If eligible, a verification code may be sent."}
    assert limiter.calls == [("otp_send", EMAIL)] and svc.calls == [EMAIL]
    limiter.allowed = False
    result = client.post("/auth/signup/resend", json=body)
    assert result.status_code == 429 and result.headers["retry-after"] == "10" and len(svc.calls) == 1
    limiter.allowed, svc.failure = True, True
    result = client.post("/auth/signup/resend", json=body)
    assert result.status_code == 503 and "private" not in result.text
    app.state.signup_resend = None
    assert client.post("/auth/signup/resend", json=body).status_code == 503
    assert client.post("/auth/signup/resend", json={"email": "bad"}).status_code == 422


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="MONGO_REPLICA_TEST_URI is not configured")
def test_live_replica_set_concurrent_resend_and_verify(monkeypatch):
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_resend_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await create_indexes(db)
            user, otp = records()
            user["signup_otp_sent_at"] = datetime.now(timezone.utc) - timedelta(seconds=61)
            await db.users.insert_one(user)
            await db.email_otps.insert_one(otp)
            queue = FakeQueue()
            resend, verify = make_service(db, queue), verifier(db)
            results = await asyncio.gather(*(resend.resend(email=EMAIL) for _ in range(5)))
            assert results == [None] * 5 and len(queue.jobs) == 1
            await resend.resend(email=EMAIL)  # Server-time cooldown blocks immediate repeat.
            assert len(queue.jobs) == 1
            assert await db.email_otps.count_documents({"user_id": str(user["_id"])}) == 2
            assert await verify.verify(email=EMAIL, otp=OTP) is None
            assert await verify.verify(email=EMAIL, otp=NEW_OTP)
            # Exercise the real snapshot/write-conflict race separately.
            await db.users.delete_many({})
            await db.email_otps.delete_many({})
            user, otp = records()
            user["signup_otp_sent_at"] = datetime.now(timezone.utc) - timedelta(seconds=61)
            await db.users.insert_one(user)
            await db.email_otps.insert_one(otp)
            queue = FakeQueue()
            resend, verify = make_service(db, queue), verifier(db)
            _, token = await asyncio.gather(resend.resend(email=EMAIL), verify.verify(email=EMAIL, otp=OTP))
            if token is None:
                assert len(queue.jobs) == 1 and await verify.verify(email=EMAIL, otp=NEW_OTP)
            else:
                assert not queue.jobs
            assert (await db.users.find_one({"_id": user["_id"]}))["email_verified"]
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_avoids_repeating_unexpired_code_and_limits_collision_attempts(monkeypatch):
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        candidates = iter([OTP, NEW_OTP])
        monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: next(candidates))
        await make_service(db, queue).resend(email=EMAIL)
        assert queue.jobs[0]["values"]["otp"] == NEW_OTP
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: OTP)
        with pytest.raises(ResendUnavailable):
            await make_service(db, queue).resend(email=EMAIL)
        assert db.docs["users"][0]["signup_otp_generation"] == 0 and len(db.docs["email_otps"]) == 1
        assert not queue.jobs
    run(scenario())


def test_excessive_unexpired_otp_records_fail_closed(monkeypatch):
    import copy
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        db.docs["email_otps"].extend(copy.deepcopy(db.docs["email_otps"][0]) for _ in range(32))
        with pytest.raises(ResendUnavailable):
            await make_service(db, queue).resend(email=EMAIL)
        assert db.docs["users"][0]["signup_otp_generation"] == 0 and not queue.jobs
    run(scenario())


def test_lifespan_enables_resend_only_with_smtp(monkeypatch):
    class Mongo:
        def __init__(self, uri):
            self.db = None
        async def connect(self):
            self.db = FakeDB()
        def close(self):
            self.db = None
    class Queue(FakeQueue):
        def start(self):
            pass
        async def close(self):
            pass
    monkeypatch.setattr("app.main.MongoDatabase", Mongo)
    monkeypatch.setattr("app.main.queue_from_settings", lambda settings, **kwargs: Queue())
    app = create_app(Settings(_env_file=None, app_signing_secret=SECRET))
    with TestClient(app):
        assert isinstance(app.state.signup_resend, SignupResendService)
    assert app.state.signup_resend is None


@pytest.mark.parametrize("field", ["email", "email_verified", "is_banned", "active_session_id",
                                    "session_version", "signup_otp_generation", "unverified_expires_at",
                                    "created_at", "signup_otp_sent_at"])
def test_resend_rejects_malformed_array_account_fields_without_sending(field):
    import copy
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        user = db.docs["users"][0]
        user[field] = [user[field]]
        before = copy.deepcopy(db.docs)
        await make_service(db, queue).resend(email=EMAIL)
        assert not queue.jobs and db.docs == before
    run(scenario())


@pytest.mark.parametrize("field", ["created_at", "signup_otp_sent_at", "signup_otp_generation"])
def test_resend_rejects_bad_cooldown_and_generation_types(field):
    import copy
    async def scenario():
        db, queue = FakeDB(), FakeQueue()
        eligible(db)
        db.docs["users"][0][field] = "invalid"
        before = copy.deepcopy(db.docs)
        await make_service(db, queue).resend(email=EMAIL)
        assert not queue.jobs and db.docs == before
    run(scenario())
