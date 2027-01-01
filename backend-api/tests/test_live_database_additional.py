"""Additional opt-in disposable MongoDB integration checks.

These run against a uniquely named temporary database, not production. They
exercise one replica primary; no multi-node failover or provider delivery.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import os
import uuid

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import DuplicateKeyError, OperationFailure
import pytest

from app.core.security import consume_nonce, issue_nonce
from app.db.mongo import INDEXES, create_indexes
from app.db.seed import SeedError, seed_database
from test_seed import config
from test_integrity_gate import evidence, principal, release, service
from app.services.integrity_check import IntegrityRejected


pytestmark = pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"),
                                reason="isolated MongoDB replica required")


def run_scenario(scenario):
    async def wrapper():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_extra_test_" + uuid.uuid4().hex]
        try:
            await scenario(db)
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    asyncio.run(wrapper())


def test_live_all_configured_indexes_and_unique_constraints():
    async def scenario(db):
        await create_indexes(db)
        await create_indexes(db)
        assert set(INDEXES) <= set(await db.list_collection_names())
        for name, expected in INDEXES.items():
            actual = await db[name].index_information()
            for keys, options in expected:
                info = actual[options["name"]]
                assert info["key"] == keys
                for key in ("unique", "expireAfterSeconds", "partialFilterExpression"):
                    if key in options:
                        assert info[key] == options[key]
        for collection, field in (("users", "email"), ("owner_config", "email"),
                                  ("plans", "plan_id"), ("plan_orders", "order_id"),
                                  ("activation_codes", "code_hash"), ("app_releases", "version_code")):
            value = 7 if field == "version_code" else "synthetic-value"
            await db[collection].insert_one({field: value})
            with pytest.raises(DuplicateKeyError):
                await db[collection].insert_one({field: value})
    run_scenario(scenario)


def test_live_conflicting_named_index_is_rejected_without_silent_replacement():
    async def scenario(db):
        await db.users.create_index([("other", 1)], name="users_email_unique")
        with pytest.raises(OperationFailure):
            await create_indexes(db)
        info = await db.users.index_information()
        assert info["users_email_unique"]["key"] == [("other", 1)]
    run_scenario(scenario)


def test_live_expired_nonce_rejected_even_before_ttl_deletion():
    async def scenario(db):
        await create_indexes(db)
        nonce = await issue_nonce(db)
        digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
        await db.security_nonces.update_one({"_id": digest}, {"$set": {
            "expires_at": datetime.now(timezone.utc) - timedelta(minutes=5)}})
        assert await consume_nonce(db, nonce) is False
        assert await consume_nonce(db, nonce) is False
    run_scenario(scenario)


def test_live_ttl_monitor_removes_expired_records_and_preserves_live_records():
    async def scenario(db):
        await create_indexes(db)
        now = datetime.now(timezone.utc)
        past, future = now - timedelta(minutes=5), now + timedelta(hours=1)
        # Synthetic documents exercise the actual TTL indexes in the same
        # monitor cycle. TTL is asynchronous and is never an auth deadline.
        documents = {
            "security_nonces": [
                {"_id": "expired", "expires_at": past},
                {"_id": "future", "expires_at": future},
            ],
            "email_otps": [
                {"_id": "expired", "email": "a@example.com", "purpose": "password_reset", "expires_at": past},
                {"_id": "future", "email": "a@example.com", "purpose": "password_reset", "expires_at": future},
            ],
            "tamper_events": [
                {"_id": "expired", "created_at": past, "expires_at": past, "reason": "synthetic"},
                {"_id": "future", "created_at": now, "expires_at": future, "reason": "synthetic"},
            ],
            "users": [
                {"_id": "expired", "email": "expired@example.com", "email_verified": False, "unverified_expires_at": past},
                {"_id": "future", "email": "future@example.com", "email_verified": False, "unverified_expires_at": future},
                {"_id": "verified", "email": "verified@example.com", "email_verified": True, "unverified_expires_at": past},
            ],
        }
        for collection, records in documents.items():
            await db[collection].insert_many(records)
        # Exercise the actual disconnected usage writer and its real TTL index;
        # age one record explicitly so the test does not wait thirty days.
        from bson import ObjectId
        from app.services.usage_accounting import UsageCounts, UsageStore, make_usage_event
        usage = UsageStore(db)
        expired_usage = make_usage_event(request_id=uuid.uuid4(), user_id=ObjectId(), model="synthetic-model",
                                         latency_ms=1, counts=UsageCounts(10, 2, 1))
        future_usage = make_usage_event(request_id=uuid.uuid4(), user_id=ObjectId(), model="synthetic-model",
                                        latency_ms=1, counts=None)
        await usage.record(expired_usage)
        await usage.record(future_usage)
        await db.agent_usage.update_one({"_id": str(expired_usage.request_id)}, {"$set": {"expires_at": past}})
        deadline = asyncio.get_running_loop().time() + 150
        while True:
            remaining = [name for name in documents if await db[name].find_one({"_id": "expired"}) is not None]
            if await db.agent_usage.find_one({"_id": str(expired_usage.request_id)}) is not None:
                remaining.append("agent_usage")
            if not remaining:
                break
            if asyncio.get_running_loop().time() >= deadline:
                pytest.fail("TTL monitor did not remove expired synthetic records: " + ", ".join(remaining))
            await asyncio.sleep(2)
        for name in documents:
            assert await db[name].find_one({"_id": "future"}) is not None
        assert await db.users.find_one({"_id": "verified"}) is not None
        assert await db.agent_usage.find_one({"_id": str(future_usage.request_id)}) == future_usage.document()
    run_scenario(scenario)


def test_live_seed_recovers_after_partial_release_write_failure():
    class FailingCollection:
        def __init__(self, collection):
            self.collection = collection
        async def update_one(self, *args, **kwargs):
            raise OperationFailure("synthetic release write failure")
        def __getattr__(self, name):
            return getattr(self.collection, name)

    class FailingDB:
        def __init__(self, db):
            self.db = db
        def __getitem__(self, name):
            return FailingCollection(self.db[name]) if name == "app_releases" else self.db[name]

    async def scenario(db):
        await create_indexes(db)
        with pytest.raises(OperationFailure):
            await seed_database(FailingDB(db), config())
        assert await db.owner_config.count_documents({}) == 1
        assert await db.app_settings.count_documents({}) == 1
        assert await db.app_releases.count_documents({}) == 0
        first_owner = await db.owner_config.find_one({"_id": "primary"})
        result = await seed_database(db, config(owner_initial_password=""))
        assert not result.owner_created and not result.settings_created
        assert result.release_created and result.plans_created == 4
        assert (await db.owner_config.find_one({"_id": "primary"}))["password_hash"] == first_owner["password_hash"]
        assert await db.plans.count_documents({}) == 4
    run_scenario(scenario)


def test_live_seed_conflict_requires_manual_repair_then_recovers():
    async def scenario(db):
        await create_indexes(db)
        await db.owner_config.insert_one({"_id": "legacy", "email": "legacy@example.com"})
        with pytest.raises(SeedError):
            await seed_database(db, config())
        assert await db.app_settings.count_documents({}) == 0
        assert await db.owner_config.count_documents({}) == 1
        # Test-only repair; operators must independently verify the real identity.
        await db.owner_config.delete_one({"_id": "legacy"})
        result = await seed_database(db, config())
        assert result.owner_created and result.settings_created and result.release_created
        assert result.plans_created == 4
    run_scenario(scenario)


def test_live_integrity_challenge_has_one_winner_under_concurrency():
    async def scenario(db):
        await create_indexes(db)
        await db.app_releases.insert_one(release())
        svc, user = service(db), principal()
        nonce = await svc.challenge(user)
        outcomes = await asyncio.gather(*(svc.check(user, evidence(nonce)) for _ in range(8)),
                                        return_exceptions=True)
        assert sum(outcome is None for outcome in outcomes) == 1
        assert sum(isinstance(outcome, IntegrityRejected) for outcome in outcomes) == 7
        assert await db.integrity_nonces.count_documents({}) == 0
    run_scenario(scenario)


def test_live_storage_records_bson_roundtrip():
    import copy
    from app.db.seed import PLAN_DEFAULTS
    from app.models import ActivationCode, AppRelease, EmailOTP, Owner, Plan, PlanOrder, TamperEvent, TaskLog, User
    from test_models import HASH

    async def scenario(db):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        records = (
            User(name="Asha", age=25, mobile="+919876543210", email="a@example.com", password_hash=HASH, created_at=now),
            Owner(email="o@example.com", alert_email="a@example.com", password_hash=HASH,
                  is_owner=True, unlimited_quota=True, created_at=now),
            Plan.model_validate({**copy.deepcopy(PLAN_DEFAULTS[0]), "created_at": now}),
            PlanOrder(order_id="o1", user_email="a@example.com", buyer_name="A", buyer_mobile="9876543210",
                      plan_id="starter", amount_inr=20, utr="1234", purchased_at=now),
            EmailOTP(email="a@example.com", purpose="signup", otp_hash="a" * 64,
                     created_at=now, expires_at=now + timedelta(minutes=5)),
            ActivationCode(code_hash="a" * 64, buyer_email="a@example.com", order_id="o1", plan_id="starter", created_at=now),
            TaskLog(user_email="a@example.com", plan_id="starter", model="flash-lite", input_tokens=1,
                    output_tokens=1, estimated_cost_inr=0.0, latency_ms=1, created_at=now),
            TamperEvent(reason="invalid", created_at=now),
            AppRelease(version_code=0, version_name="0.0.0", created_at=now),
        )
        for record in records:
            collection = db["synthetic_" + type(record).__name__.lower()]
            result = await collection.insert_one(record.to_mongo())
            raw = await collection.find_one({"_id": result.inserted_id})
            assert raw is not None
            restored = type(record).model_validate(raw)
            assert restored.to_mongo() == raw
            for field in record._mongo_sensitive_fields:
                assert field not in restored.model_dump()
                assert raw[field] == record.to_mongo()[field]
    run_scenario(scenario)


def test_live_expired_password_reset_code_cannot_change_password(monkeypatch):
    from test_password_reset import CODE, EMAIL, NEW, db_with_user, svc
    from test_signup_verification import FakeQueue
    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)

    async def scenario(db):
        await create_indexes(db)
        # Keep the expired document present to exercise the guard itself,
        # rather than relying on the asynchronous TTL monitor to delete it.
        await db.email_otps.drop_index("otps_expires_ttl")
        user = db_with_user().docs["users"][0]
        await db.users.insert_one(user)
        service = svc(db, FakeQueue())
        try:
            await service.request(email=EMAIL)
            now = datetime.now(timezone.utc)
            await db.email_otps.update_one({"email": EMAIL, "purpose": "password_reset"},
                {"$set": {"created_at": now - timedelta(minutes=20), "expires_at": now - timedelta(seconds=10)}})
            assert not await service.confirm(email=EMAIL, otp=CODE, new_password=NEW)
            otp = await db.email_otps.find_one({"email": EMAIL, "purpose": "password_reset"})
            assert otp is not None and otp["used_at"] is None
            actual = await db.users.find_one({"_id": user["_id"]})
            assert actual["password_hash"] == user["password_hash"]
            assert actual["session_version"] == user["session_version"]
        finally:
            await service.close()
    run_scenario(scenario)


def test_live_legacy_signup_bson_verification_and_resend(monkeypatch):
    from test_signup_verification import EMAIL, OTP, records, service as verifier
    from test_signup_resend import NEW_OTP, make_service
    from test_signup_verification import FakeQueue

    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: NEW_OTP)

    async def scenario(db):
        await create_indexes(db)
        now = datetime.now(timezone.utc)
        user, otp = records()
        user.pop("signup_otp_generation", None)
        user.pop("signup_otp_sent_at", None)
        otp.pop("signup_generation", None)
        user.update(created_at=now - timedelta(minutes=2), unverified_expires_at=now + timedelta(hours=1))
        otp.update(created_at=now - timedelta(minutes=1), expires_at=now + timedelta(minutes=5))
        await db.users.insert_one(user)
        await db.email_otps.insert_one(otp)
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is not None
        await db.users.delete_many({})
        await db.email_otps.delete_many({})
        await db.users.insert_one(user)
        await db.email_otps.insert_one(otp)
        queue = FakeQueue()
        await make_service(db, queue).resend(email=EMAIL)
        saved = await db.users.find_one({"_id": user["_id"]})
        assert saved["signup_otp_generation"] == 1 and len(queue.jobs) == 1
        assert await verifier(db).verify(email=EMAIL, otp=OTP) is None
        assert await verifier(db).verify(email=EMAIL, otp=NEW_OTP) is not None
    run_scenario(scenario)


def test_live_http_password_and_otp_transfer_with_real_replica(monkeypatch):
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard, SessionRevoked
    from app.core.security import create_access_token
    from app.main import create_app
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD, SECRET
    from test_session_transfer import CODE, active_db, service
    from test_signup_verification import FakeQueue
    from test_session_transfer import FakeLimiter

    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)

    async def scenario(db):
        await create_indexes(db)
        user = active_db().docs["users"][0]
        await db.users.insert_one(user)
        old_token = create_access_token(email=EMAIL, role="user", session_id=user["active_session_id"],
                                        session_version=user["session_version"], secret=SECRET)
        queue = FakeQueue()
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = FakeLimiter()
        app.state.login_service = LoginService(db, secret=SecretStr(SECRET))
        app.state.session_transfer = service(db, queue)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                wrong = {"email": EMAIL, "password": "wrong"}
                correct = {"email": EMAIL, "password": PASSWORD}
                assert (await client.post("/auth/session/transfer/request", json=wrong)).status_code == 401
                assert not queue.jobs and await db.email_otps.count_documents({}) == 0
                assert (await client.post("/auth/session/transfer/request", json=correct)).status_code == 202
                assert len(queue.jobs) == 1
                body = {**correct, "otp": CODE, "phone_label": "My phone"}
                response = await client.post("/auth/session/transfer/confirm", json=body)
                assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
                new_token = response.json()["access_token"]
                guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
                await guard.validate(new_token)
                with pytest.raises(SessionRevoked):
                    await guard.validate(old_token)
                assert (await client.post("/auth/session/transfer/confirm", json=body)).status_code == 400
        finally:
            await app.state.login_service.close()
    run_scenario(scenario)


def test_live_shared_otp_send_budget_across_http_routes(monkeypatch):
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD, SECRET
    from test_password_reset import svc as reset_service
    from test_session_transfer import CODE, active_db, service as transfer_service
    from test_signup_resend import make_service as resend_service
    from test_signup_verification import FakeQueue

    monkeypatch.setattr("app.services.password_reset.generate_otp", lambda: CODE)
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)

    async def scenario(db):
        await create_indexes(db)
        await db.users.insert_one(active_db().docs["users"][0])
        queue = FakeQueue()
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.login_service = LoginService(db, secret=SecretStr(SECRET))
        app.state.signup_resend = resend_service(db, queue)
        app.state.password_reset = reset_service(db, queue)
        app.state.session_transfer = transfer_service(db, queue)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                assert (await client.post("/auth/signup/resend", json={"email": EMAIL})).status_code == 202
                assert (await client.post("/auth/password/reset/request", json={"email": EMAIL})).status_code == 202
                assert (await client.post("/auth/session/transfer/request", json={"email": EMAIL, "password": PASSWORD})).status_code == 202
                before = len(queue.jobs)
                denied = await client.post("/auth/signup/resend", json={"email": EMAIL})
                assert denied.status_code == 429 and int(denied.headers["retry-after"]) > 0
                assert len(queue.jobs) == before == 2
                assert await db.email_otps.count_documents({}) == 2
        finally:
            await app.state.login_service.close()
            await app.state.password_reset.close()
    run_scenario(scenario)


@pytest.mark.parametrize("interference", ["expire", "delete"])
def test_live_signup_otp_expiry_or_deletion_during_verification(interference):
    """Race after the transaction read but before its conditional OTP write."""
    from test_signup_verification import EMAIL, OTP, records, service

    class PausedCollection:
        def __init__(self, collection, gate):
            self.collection, self.gate = collection, gate
        def __getattr__(self, name):
            return getattr(self.collection, name)
        async def update_one(self, *args, **kwargs):
            if not self.gate["arrived"].is_set():
                self.gate["arrived"].set()
                await self.gate["release"].wait()
            return await self.collection.update_one(*args, **kwargs)

    class PausedDatabase:
        def __init__(self, db, gate):
            self.db, self.gate = db, gate
            self.client = db.client
        def __getitem__(self, name):
            collection = self.db[name]
            return PausedCollection(collection, self.gate) if name == "email_otps" else collection

    async def scenario(db):
        await create_indexes(db)
        user, otp = records()
        now = datetime.now(timezone.utc)
        user["unverified_expires_at"] = now + timedelta(hours=1)
        otp.update(created_at=now - timedelta(minutes=1), expires_at=now + timedelta(minutes=5))
        await db.users.insert_one(user)
        await db.email_otps.insert_one(otp)
        gate = {"arrived": asyncio.Event(), "release": asyncio.Event()}
        task = asyncio.create_task(service(PausedDatabase(db, gate)).verify(email=EMAIL, otp=OTP))
        try:
            await asyncio.wait_for(gate["arrived"].wait(), timeout=8)
            if interference == "expire":
                await db.email_otps.update_one({"_id": otp["_id"]}, {"$set": {"expires_at": now - timedelta(seconds=1)}})
            else:
                # Simulates the deletion side of the asynchronous TTL race;
                # the actual monitor is covered by the separate TTL test.
                await db.email_otps.delete_one({"_id": otp["_id"]})
            gate["release"].set()
            assert await asyncio.wait_for(task, timeout=8) is None
            saved = await db.users.find_one({"_id": user["_id"]})
            assert saved["email_verified"] is False and saved["active_session_id"] is None
            assert saved["session_version"] == 0
        finally:
            gate["release"].set()
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    run_scenario(scenario)


def test_live_http_password_reset_send_and_confirm_limits():
    import httpx
    from app.config import Settings
    from app.core.rate_limiter import POLICIES, RateLimiter
    from app.main import create_app
    from test_login import EMAIL, SECRET
    from test_password_reset import CODE, NEW

    class RecordingReset:
        def __init__(self):
            self.sent = 0
            self.confirmed = 0
        async def request(self, *, email):
            assert email == EMAIL
            self.sent += 1
        async def confirm(self, *, email, otp, new_password):
            assert email == EMAIL and otp == CODE and new_password == NEW
            self.confirmed += 1
            return False

    async def scenario(db):
        await create_indexes(db)
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.password_reset = RecordingReset()
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for _ in range(POLICIES["otp_send"].email.limit):
                assert (await client.post("/auth/password/reset/request", json={"email": EMAIL})).status_code == 202
            denied = await client.post("/auth/password/reset/request", json={"email": EMAIL})
            assert denied.status_code == 429 and int(denied.headers["retry-after"]) > 0
            assert app.state.password_reset.sent == POLICIES["otp_send"].email.limit
            body = {"email": EMAIL, "otp": CODE, "new_password": NEW}
            for _ in range(POLICIES["otp_verify"].email.limit):
                assert (await client.post("/auth/password/reset/confirm", json=body)).status_code == 400
            denied = await client.post("/auth/password/reset/confirm", json=body)
            assert denied.status_code == 429 and int(denied.headers["retry-after"]) > 0
            assert app.state.password_reset.confirmed == POLICIES["otp_verify"].email.limit
    run_scenario(scenario)


def test_live_http_integrity_report_never_grants_agent_or_revived_session():
    """A matching self-report is neither attestation nor an authorization grant."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from test_active_session import active_record, token_for
    from test_login import SECRET

    class Trap:
        def __getattribute__(self, name):
            raise AssertionError("disabled agent must not invoke a provider or quota service")

    async def scenario(db):
        await create_indexes(db)
        user = active_record()
        await db.users.insert_one(user)
        await db.app_releases.insert_one(release())
        token = token_for(user)
        app = create_app(Settings(_env_file=None))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.integrity_service = service(db)
        app.state.agent_gateway, app.state.quota_service = Trap(), Trap()
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"Authorization": "Bearer " + token}
            result = await client.post("/integrity/challenge", headers=headers)
            assert result.status_code == 201 and result.headers["cache-control"] == "no-store"
            report = evidence(result.json()["nonce"]).model_dump()
            match = await client.post("/integrity/check", headers=headers, json=report)
            assert match.status_code == 200
            assert match.json() == {"status": "metadata_match_unverified", "attested": False}
            for path in ("/agent/chat", "/agent/step"):
                # Neither matching client metadata nor the report response is a bearer grant.
                anonymous = await client.post(path, json={"integrity": match.json(), "evidence": report})
                assert anonymous.status_code == 401
                denied = await client.post(path, headers=headers, json={"integrity": match.json()})
                assert denied.status_code == 503 and denied.json()["error"]["code"] == "AGENT_GUARDS_UNAVAILABLE"
                assert denied.headers["cache-control"] == "no-store"
            await db.users.update_one({"_id": user["_id"]}, {"$inc": {"session_version": 1}})
            for path in ("/agent/chat", "/agent/step"):
                revoked = await client.post(path, headers=headers, json={"integrity": match.json()})
                assert revoked.status_code == 401 and revoked.json()["error"]["code"] == "SESSION_REVOKED"
            replay = await client.post("/integrity/check", headers=headers, json=report)
            assert replay.status_code == 401
    run_scenario(scenario)


def test_live_lost_or_delayed_signup_mail_can_recover_through_resend(monkeypatch):
    from pydantic import SecretStr
    from app.models.auth import SignupRequest
    from app.services.signup import SignupService
    from test_signup import BODY, SECRET
    from test_signup_resend import make_service as resend_service
    from test_signup_verification import FakeQueue, service as verification_service

    first_code, second_code = "123456", "654321"
    monkeypatch.setattr("app.services.signup.generate_otp", lambda: first_code)
    monkeypatch.setattr("app.services.signup_resend.generate_otp", lambda: second_code)

    async def scenario(db):
        await create_indexes(db)
        queue = FakeQueue()
        signup = SignupService(db, queue, secret=SecretStr(SECRET))
        email = "asha@example.com"
        try:
            await signup.signup(SignupRequest(**BODY))
            assert len(queue.jobs) == 1 and queue.jobs[0]["values"]["otp"] == first_code
            # Simulate a lost or late first message; the queue is fake, not a mail provider.
            await db.users.update_one({"email": email}, [{"$set": {
                "signup_otp_sent_at": {"$dateSubtract": {"startDate": "$$NOW", "unit": "second", "amount": 61}}
            }}])
            await resend_service(db, queue).resend(email=email)
            assert len(queue.jobs) == 2 and queue.jobs[1]["values"]["otp"] == second_code
            verify = verification_service(db)
            assert await verify.verify(email=email, otp=first_code) is None
            token = await verify.verify(email=email, otp=second_code)
            assert token is not None
            saved = await db.users.find_one({"email": email})
            assert saved["email_verified"] and saved["active_session_id"] is not None
            assert await verify.verify(email=email, otp=first_code) is None
        finally:
            await signup.close()
    run_scenario(scenario)


def test_live_lost_verification_response_recovers_via_authenticated_transfer(monkeypatch):
    from pydantic import SecretStr
    from app.core.active_session import ActiveSessionGuard, SessionRevoked
    from app.services.login import LoginService, SessionAlreadyActive
    from test_login import EMAIL, HASH, PASSWORD, SECRET
    from test_session_transfer import service as transfer_service
    from test_signup_verification import OTP, FakeQueue, records, service as verification_service

    new_code = "654321"
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: new_code)

    async def scenario(db):
        await create_indexes(db)
        user, otp = records()
        now = datetime.now(timezone.utc)
        user.update(password_hash=HASH, unverified_expires_at=now + timedelta(hours=1))
        otp.update(created_at=now, expires_at=now + timedelta(minutes=5))
        await db.users.insert_one(user)
        await db.email_otps.insert_one(otp)
        login = LoginService(db, secret=SecretStr(SECRET))
        try:
            verifier = verification_service(db)
            lost_token = await verifier.verify(email=EMAIL, otp=OTP)
            assert lost_token is not None and await verifier.verify(email=EMAIL, otp=OTP) is None
            with pytest.raises(SessionAlreadyActive):
                await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            authenticated = await login.authenticate(email=EMAIL, password=PASSWORD)
            queue = FakeQueue()
            transfer = transfer_service(db, queue)
            await transfer.start(authenticated)
            assert len(queue.jobs) == 1 and queue.jobs[0]["values"]["otp"] == new_code
            authenticated = await login.authenticate(email=EMAIL, password=PASSWORD)
            recovered = await transfer.confirm(authenticated, otp=new_code, phone_label="My phone")
            assert recovered is not None
            guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            await guard.validate(recovered)
            with pytest.raises(SessionRevoked):
                await guard.validate(lost_token)
        finally:
            await login.close()
    run_scenario(scenario)


def test_live_lost_transfer_response_recovers_after_cooldown(monkeypatch):
    from pydantic import SecretStr
    from app.core.active_session import ActiveSessionGuard, SessionRevoked
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD, SECRET
    from test_session_transfer import active_db, service as transfer_service
    from test_signup_verification import FakeQueue

    first_code, second_code = "123456", "654321"
    codes = iter([first_code, second_code])
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: next(codes))

    async def scenario(db):
        await create_indexes(db)
        user = active_db().docs["users"][0]
        await db.users.insert_one(user)
        login = LoginService(db, secret=SecretStr(SECRET))
        queue = FakeQueue()
        transfer = transfer_service(db, queue)
        try:
            current = await login.authenticate(email=EMAIL, password=PASSWORD)
            await transfer.start(current)
            current = await login.authenticate(email=EMAIL, password=PASSWORD)
            lost = await transfer.confirm(current, otp=first_code, phone_label="My phone")
            assert lost is not None
            current = await login.authenticate(email=EMAIL, password=PASSWORD)
            await transfer.start(current)
            assert len([job for job in queue.jobs if job["template"] == "session_transfer_otp"]) == 1
            # Advance the stored cooldown, not wall-clock time or OTP expiry.
            await db.users.update_one({"_id": user["_id"]}, [{"$set": {
                "transfer_otp_sent_at": {"$dateSubtract": {"startDate": "$$NOW", "unit": "second", "amount": 61}}
            }}])
            await transfer.start(current)
            assert len([job for job in queue.jobs if job["template"] == "session_transfer_otp"]) == 2
            current = await login.authenticate(email=EMAIL, password=PASSWORD)
            assert await transfer.confirm(current, otp=first_code, phone_label="My phone") is None
            recovered = await transfer.confirm(current, otp=second_code, phone_label="My phone")
            assert recovered is not None
            guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            await guard.validate(recovered)
            with pytest.raises(SessionRevoked):
                await guard.validate(lost)
        finally:
            await login.close()
    run_scenario(scenario)


def test_live_seed_preflight_and_owner_bootstrap_rerun():
    from urllib.parse import urlsplit, urlunsplit
    from app.db.seed import _run

    async def scenario(outer_db):
        # A shorter independent name obeys the bootstrap CLI's 48-char limit.
        name = "firangi_boot_" + uuid.uuid4().hex
        db = outer_db.client[name]
        parts = urlsplit(os.environ["MONGO_REPLICA_TEST_URI"])
        uri = urlunsplit((parts.scheme, parts.netloc, "/" + name, parts.query, ""))
        try:
            settings = config(mongo_uri=uri, seed_target_database=name)
            first = await _run(settings)
            assert first.owner_created and first.settings_created and first.release_created and first.plans_created == 4
            owner = await db.owner_config.find_one({"_id": "primary"})
            assert owner and owner["is_owner"] is True
            second = await _run(config(mongo_uri=uri, seed_target_database=name, owner_initial_password=""))
            assert not second.owner_created and not second.settings_created and not second.release_created
            assert second.plans_created == 0
            assert (await db.owner_config.find_one({"_id": "primary"}))["password_hash"] == owner["password_hash"]
            assert await db.owner_config.count_documents({}) == 1
        finally:
            await outer_db.client.drop_database(name)
    run_scenario(scenario)


def test_live_owner_otp_lockout_and_new_challenge_recovery(monkeypatch):
    """Real replica transaction; fake queue and artificial cooldown aging, not real mail."""
    from app.core.security import verify_access_token
    from test_owner_login import CODE, EMAIL, PASSWORD, SECRET, FakeQueue, make_service, owner_record

    codes = iter([CODE, "654321"])
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: next(codes))
    async def scenario(db):
        await create_indexes(db)
        await db.owner_config.insert_one(owner_record(twofa=True))
        queue = FakeQueue()
        service = make_service(db, queue)
        try:
            await service.login(await service.authenticate(EMAIL, PASSWORD))
            assert len(queue.jobs) == 1 and queue.jobs[0]["values"]["otp"] == CODE
            owner = await service.authenticate(EMAIL, PASSWORD)
            for _ in range(5):
                assert await service.confirm(owner, "999999") is None
            assert await service.confirm(owner, CODE) is None
            old = await db.email_otps.find_one({"email": EMAIL, "purpose": "owner_2fa"})
            assert old["attempts"] == 5 and old.get("used_at") is None
            assert (await db.owner_config.find_one({"_id": "primary"}))["active_session_id"] is None
            # Controlled expiry simulates elapsed cooldown; does not bypass a live provider.
            await db.owner_config.update_one({"_id": "primary"}, [{"$set": {
                "owner_otp_sent_at": {"$subtract": ["$$NOW", 61000]}}}])
            await service.login(await service.authenticate(EMAIL, PASSWORD))
            assert len(queue.jobs) == 2 and queue.jobs[-1]["values"]["otp"] == "654321"
            current = await service.authenticate(EMAIL, PASSWORD)
            assert await service.confirm(current, CODE) is None
            token = await service.confirm(current, "654321")
            assert verify_access_token(token, secret=SECRET)["role"] == "owner"
            assert await service.confirm(await service.authenticate(EMAIL, PASSWORD), "654321") is None
        finally:
            await service.close()
    run_scenario(scenario)


def test_live_owner_http_password_rate_limit_and_elapsed_window_recovery():
    """Real owner service and Mongo limiter; simulated age rather than a 15-minute wait."""
    import httpx
    from app.config import Settings
    from app.core.rate_limiter import POLICIES, RateLimiter
    from app.core.security import verify_access_token
    from app.main import create_app
    from test_owner_login import EMAIL, PASSWORD, SECRET, make_service, owner_record

    async def scenario(db):
        await create_indexes(db)
        await db.owner_config.insert_one(owner_record())
        app = create_app(Settings(_env_file=None))
        limiter = RateLimiter(db, secret=SECRET)
        app.state.rate_limiter = limiter
        app.state.owner_login = make_service(db)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                for _ in range(POLICIES["owner_login"].email.limit):
                    result = await client.post("/auth/owner/login", json={"email": EMAIL, "password": "wrong password"})
                    assert result.status_code == 401 and "wrong password" not in result.text
                denied = await client.post("/auth/owner/login", json={"email": EMAIL, "password": PASSWORD})
                assert denied.status_code == 429 and int(denied.headers["retry-after"]) > 0
                assert (await db.owner_config.find_one({"_id": "primary"}))["active_session_id"] is None
                # Simulate the event window elapsing using database server time.
                bucket = limiter._bucket("owner_login", "email", EMAIL)
                changed = await db.rate_limit_windows.update_one({"_id": bucket}, [{"$set": {
                    "events": [{"$subtract": ["$$NOW", 901000]}]}}])
                assert changed.matched_count == 1
                recovered = await client.post("/auth/owner/login", json={"email": EMAIL, "password": PASSWORD})
                assert recovered.status_code == 200
                assert recovered.headers["cache-control"] == "no-store"
                assert verify_access_token(recovered.json()["access_token"], secret=SECRET)["role"] == "owner"
        finally:
            await app.state.owner_login.close()
    run_scenario(scenario)


def test_live_usage_writer_roundtrip_concurrent_duplicates_and_conflicts():
    """One-node Mongo integration for a disconnected prototype, not actual provider usage."""
    from dataclasses import replace
    from decimal import Decimal
    from bson import ObjectId
    from app.services.usage_accounting import (PriceSchedule, UsageCounts, UsageStore,
                                                UsageUnavailable, make_usage_event)
    async def scenario(db):
        await create_indexes(db)
        user = ObjectId()
        event = make_usage_event(request_id=uuid.uuid4(), user_id=user, model="synthetic-model", latency_ms=42,
            counts=UsageCounts(1_000_000, 500_000, 250_000),
            pricing=PriceSchedule("synthetic-v1", Decimal("1.25"), Decimal("2")))
        store = UsageStore(db)
        await asyncio.gather(*(store.record(event) for _ in range(20)))
        assert await db.agent_usage.count_documents({}) == 1
        document = await db.agent_usage.find_one({"_id": str(event.request_id)})
        assert document == event.document()
        assert document["usage_status"] == "reported" and document["estimated_cost_inr"] == "2.750000"
        assert not {"prompt", "output", "api_key", "email"}.intersection(document)
        for conflicting in (replace(event, latency_ms=43), replace(event, user_id=ObjectId()),
                            replace(event, counts=UsageCounts(1, 2, 3))):
            with pytest.raises(UsageUnavailable):
                await store.record(conflicting)
        assert await db.agent_usage.find_one({"_id": str(event.request_id)}) == document
        unknown = make_usage_event(request_id=uuid.uuid4(), user_id=user, model="synthetic-model", latency_ms=7,
                                   counts=None)
        await store.record(unknown)
        assert await db.agent_usage.find_one({"_id": str(unknown.request_id)}) == unknown.document()
        assert unknown.document()["usage_status"] == "unknown"
        assert unknown.document()["estimated_cost_inr"] is None
    run_scenario(scenario)


def test_live_usage_unknown_write_recovers_only_with_identical_event():
    """Simulate lost response after an actual majority write, not a network/failover drill."""
    from dataclasses import replace
    from bson import ObjectId
    from app.services.usage_accounting import UsageCounts, UsageStore, UsageUnavailable, make_usage_event

    class LoseInsertResponse:
        def __init__(self, real):
            self.real = real
            self.calls = 0
        def with_options(self, **kwargs):
            self.real = self.real.with_options(**kwargs)
            return self
        async def insert_one(self, document):
            self.calls += 1
            await self.real.insert_one(document)
            raise TimeoutError("synthetic lost write response")
        def __getattr__(self, key):
            return getattr(self.real, key)

    class WrappedDB:
        def __init__(self, db):
            self.collection = LoseInsertResponse(db.agent_usage)
        def __getitem__(self, name):
            assert name == "agent_usage"
            return self.collection

    async def scenario(db):
        await create_indexes(db)
        event = make_usage_event(request_id=uuid.uuid4(), user_id=ObjectId(), model="synthetic-model", latency_ms=7,
                                 counts=UsageCounts(4, 2, 1))
        wrapped = WrappedDB(db)
        with pytest.raises(UsageUnavailable) as error:
            await UsageStore(wrapped).record(event)
        assert "synthetic" not in str(error.value) and wrapped.collection.calls == 1
        assert await db.agent_usage.find_one({"_id": str(event.request_id)}) == event.document()
        with pytest.raises(UsageUnavailable):
            await UsageStore(db).record(replace(event, latency_ms=8))
        await UsageStore(db).record(event)
        assert await db.agent_usage.count_documents({}) == 1
    run_scenario(scenario)


def test_live_usage_duplicate_guard_does_not_survive_record_deletion():
    """Document the limitation: this prototype must not enforce production idempotency."""
    from bson import ObjectId
    from app.services.usage_accounting import UsageCounts, UsageStore, make_usage_event
    async def scenario(db):
        await create_indexes(db)
        event = make_usage_event(request_id=uuid.uuid4(), user_id=ObjectId(), model="synthetic-model", latency_ms=2,
                                 counts=UsageCounts(1, 1, 0))
        store = UsageStore(db)
        await store.record(event)
        # Simulates a record disappearing after TTL/retention; no ledger or
        # authenticated epoch prevents the same event from being accepted again.
        result = await db.agent_usage.delete_one({"_id": str(event.request_id)})
        assert result.deleted_count == 1
        await store.record(event)
        assert await db.agent_usage.find_one({"_id": str(event.request_id)}) == event.document()
    run_scenario(scenario)


def test_live_integrity_alert_throttling_per_subject_and_global():
    """Real Mongo buckets, fake queue: no claims about SMTP or deployed abuse controls."""
    from dataclasses import replace
    from bson import ObjectId
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        await db.owner_config.insert_one({"_id": "primary", "alert_email": "alerts@example.com"})
        queue = FakeQueue()
        svc = service(db, queue)
        subjects = [replace(principal(), user_id=ObjectId(), email=f"person{i}@example.com") for i in range(6)]

        async def reject(user):
            with pytest.raises(IntegrityRejected):
                await svc.check(user, evidence("x" * 43))

        await reject(subjects[0])
        await reject(subjects[0])
        assert len(queue.jobs) == 0
        # Simulate several app workers sharing MongoDB. Only one alert for the subject.
        await asyncio.gather(*(reject(subjects[0]) for _ in range(8)))
        assert len(queue.jobs) == 1
        for user in subjects[1:]:
            for _ in range(3):
                await reject(user)
        assert len(queue.jobs) == 5  # one subject was denied by the global hourly bucket
        assert all(job["template"] == "integrity_warning" for job in queue.jobs)
        assert all("person" not in repr(job) and "x" * 43 not in repr(job) for job in queue.jobs)
        assert await db.tamper_events.count_documents({}) == 25
        # Age limiter events artificially; this tests sliding-window recovery,
        # not actual one-hour wall-clock behavior or external delivery.
        old = datetime.now(timezone.utc) - timedelta(hours=2)
        await db.rate_limit_windows.update_many({}, {"$set": {"events": [old]}})
        await reject(subjects[0])
        assert len(queue.jobs) == 6
    run_scenario(scenario)


def test_live_lost_login_response_recovers_through_password_and_transfer_otp(monkeypatch):
    """Simulated lost HTTP response; real Mongo and limiter, fake mail, no device."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.login import LoginService
    from test_login import EMAIL, PASSWORD, SECRET, user_record
    from test_session_transfer import service as transfer_service
    from test_signup_verification import FakeQueue

    code = "654321"
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: code)

    async def scenario(db):
        await create_indexes(db)
        await db.users.insert_one(user_record())
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.login_service = LoginService(db, secret=SecretStr(SECRET))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        queue = FakeQueue()
        app.state.session_transfer = transfer_service(db, queue)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                credentials = {"email": EMAIL, "password": PASSWORD}
                first = await client.post("/auth/login", json={**credentials, "phone_label": "My phone"})
                assert first.status_code == 200 and first.headers["cache-control"] == "no-store"
                # We retain the token only for later revocation assertion; the
                # simulated caller treats the login response as lost.
                lost = first.json()["access_token"]
                repeated = await client.post("/auth/login", json={**credentials, "phone_label": "My phone"})
                assert repeated.status_code == 409 and repeated.json()["error"]["code"] == "SESSION_ALREADY_ACTIVE"
                assert (await client.post("/auth/session/transfer/request", json=credentials)).status_code == 202
                assert len(queue.jobs) == 1 and queue.jobs[0]["values"]["otp"] == code
                result = await client.post("/auth/session/transfer/confirm", json={**credentials, "otp": code,
                                                                                  "phone_label": "Android phone"})
                assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
                replacement = result.json()["access_token"]
                assert (await client.get("/auth/session", headers={"Authorization": "Bearer " + lost})).status_code == 401
                assert (await client.get("/auth/session", headers={"Authorization": "Bearer " + replacement})).status_code == 200
        finally:
            await app.state.login_service.close()
    run_scenario(scenario)


@pytest.mark.parametrize("change", ["password", "disable_2fa"])
def test_live_synthetic_owner_credential_change_invalidates_old_state(monkeypatch, change):
    """Tests a synthetic CAS only; this is not an operator rotation tool or approval."""
    from pydantic import SecretStr
    from pymongo.write_concern import WriteConcern
    from app.core.owner_session import OwnerSessionGuard
    from app.core.active_session import SessionRevoked
    from app.core.security import hash_password
    from app.services.owner_login import InvalidOwnerCredentials
    from test_owner_login import CODE, EMAIL, PASSWORD, SECRET, FakeQueue, make_service, owner_record

    new_password = "synthetic-replacement-password"
    codes = iter([CODE, "654321", "345678"])
    monkeypatch.setattr("app.services.owner_login.generate_otp", lambda: next(codes))

    async def scenario(db):
        await create_indexes(db)
        await db.owner_config.insert_one(owner_record(twofa=True))
        queue = FakeQueue()
        svc = make_service(db, queue)
        try:
            await svc.login(await svc.authenticate(EMAIL, PASSWORD))
            old_token = await svc.confirm(await svc.authenticate(EMAIL, PASSWORD), CODE)
            assert old_token
            guard = OwnerSessionGuard(db, secret=SecretStr(SECRET))
            await guard.validate(old_token)
            await db.owner_config.update_one({"_id": "primary"}, [{"$set": {
                "owner_otp_sent_at": {"$subtract": ["$$NOW", 61000]}}}])
            await svc.login(await svc.authenticate(EMAIL, PASSWORD))
            old_snapshot = await svc.authenticate(EMAIL, PASSWORD)
            assert queue.jobs[-1]["values"]["otp"] == "654321"
            before = await db.owner_config.find_one({"_id": "primary"})
            changes = {"active_session_id": None, "session_expires_at": None,
                       "session_last_activity_at": None, "owner_otp_sent_at": None}
            if change == "password":
                changes["password_hash"] = hash_password(new_password)
            else:
                changes["email_2fa_enabled"] = False
            result = await db.owner_config.with_options(write_concern=WriteConcern("majority")).update_one({
                "_id": "primary", "session_version": before["session_version"],
                "owner_otp_generation": before["owner_otp_generation"], "password_hash": before["password_hash"],
                "email_2fa_enabled": True,
            }, {"$set": changes, "$inc": {"session_version": 1, "owner_otp_generation": 1}})
            assert result.matched_count == 1
            with pytest.raises(SessionRevoked):
                await guard.validate(old_token)
            assert await svc.confirm(old_snapshot, "654321") is None
            jobs_before = len(queue.jobs)
            assert await svc.login(old_snapshot) is None
            assert len(queue.jobs) == jobs_before
            if change == "password":
                with pytest.raises(InvalidOwnerCredentials):
                    await svc.authenticate(EMAIL, PASSWORD)
                new_snapshot = await svc.authenticate(EMAIL, new_password)
                assert await svc.login(new_snapshot) is None
                replacement = await svc.confirm(await svc.authenticate(EMAIL, new_password), "345678")
            else:
                replacement = await svc.login(await svc.authenticate(EMAIL, PASSWORD))
            assert replacement
            await guard.validate(replacement)
        finally:
            await svc.close()
    run_scenario(scenario)


def test_live_signup_generic_responses_and_timing_samples(record_property):
    """Compare synthetic response/timing samples, not a non-enumeration proof."""
    import httpx
    import statistics
    import time
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.rate_limiter import Policy, RateLimiter, Rule
    from app.main import create_app
    from app.services.signup import SignupService
    from test_signup import BODY, SECRET, Queue

    async def scenario(db):
        await create_indexes(db)
        queue = Queue()
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET, policies={"otp_send": Policy(Rule(100, 3600), Rule(100, 3600))})
        app.state.signup_service = SignupService(db, queue, secret=SecretStr(SECRET))
        transport = httpx.ASGITransport(app=app, client=("192.0.2.10", 1234))
        new_times, duplicate_times = [], []
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                # Establish the duplicate path before randomized paired samples.
                assert (await client.post("/auth/signup", json=BODY)).status_code == 202
                for i in range(8):
                    requests = [("new", {**BODY, "email": f"new{i}@example.com"}), ("duplicate", BODY)]
                    if i % 2: requests.reverse()
                    for kind, body in requests:
                        started = time.perf_counter()
                        response = await client.post("/auth/signup", json=body)
                        elapsed = time.perf_counter() - started
                        assert response.status_code == 202
                        assert response.json() == {"message": "If eligible, a verification code may be sent."}
                        assert response.headers["cache-control"] == "no-store"
                        (new_times if kind == "new" else duplicate_times).append(elapsed)
            assert len(queue.jobs) == 9 and len(new_times) == len(duplicate_times) == 8
            assert all(value > 0 for value in new_times + duplicate_times)
            # Report only aggregate measurements; do not assert equal timing or
            # conclude resistance to a real-world account-enumeration attack.
            record_property("signup_new_median_ms", round(statistics.median(new_times) * 1000, 1))
            record_property("signup_duplicate_median_ms", round(statistics.median(duplicate_times) * 1000, 1))
        finally:
            await app.state.signup_service.close()
    run_scenario(scenario)


def test_live_signup_ip_and_email_abuse_budgets():
    """Real default MongoDB budgets and service; fake delivery, synthetic users."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.signup import SignupService
    from test_signup import BODY, SECRET, Queue

    async def scenario(db):
        await create_indexes(db)
        queue = Queue()
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.signup_service = SignupService(db, queue, secret=SecretStr(SECRET))
        async def post(ip, email):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=(ip, 1)), base_url="http://test") as client:
                return await client.post("/auth/signup", json={**BODY, "email": email})
        try:
            # Three requests for one email from different IPs, then the shared
            # email budget denies the fourth before hashing or queue submission.
            for i in range(3):
                assert (await post(f"198.51.100.{i+1}", "same@example.com")).status_code == 202
            denied = await post("198.51.100.4", "same@example.com")
            assert denied.status_code == 429 and int(denied.headers["retry-after"]) > 0
            assert len(queue.jobs) == 1
            # A single IP exhausting its 20-send budget across distinct accounts.
            for i in range(20):
                assert (await post("192.0.2.25", f"ip{i}@example.com")).status_code == 202
            blocked = await post("192.0.2.25", "overflow@example.com")
            assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
            assert len(queue.jobs) == 21
            assert await db.users.count_documents({"email": "overflow@example.com"}) == 0
        finally:
            await app.state.signup_service.close()
    run_scenario(scenario)


def test_live_integrity_rejection_record_minimizes_data_and_has_expiry():
    """Disposable replica schema/TTL-index check, not a retention or privacy sign-off."""
    from dataclasses import replace
    from bson import ObjectId
    import re

    async def scenario(db):
        await create_indexes(db)
        user = principal()
        other = replace(user, user_id=ObjectId(), email="other@example.com")
        svc = service(db)
        for session in (user, user, other):
            with pytest.raises(IntegrityRejected):
                await svc.check(session, evidence("x" * 43))
        records = await db.tamper_events.find({}).sort("_id", 1).to_list(length=4)
        assert len(records) == 3
        for item in records:
            assert set(item) == {"_id", "user_email", "ip", "reason", "app_version", "subject_digest",
                                 "version_code", "created_at", "expires_at"}
            assert item["user_email"] is None and item["ip"] is None and item["app_version"] is None
            assert item["reason"] == "invalid_nonce" and item["version_code"] == 7
            assert re.fullmatch(r"[0-9a-f]{64}", item["subject_digest"])
            assert item["expires_at"] - item["created_at"] == timedelta(days=30)
            assert user.email not in repr(item) and other.email not in repr(item)
            assert str(user.user_id) not in repr(item) and user.session_id not in repr(item)
            assert "x" * 43 not in repr(item)
        subjects = [item["subject_digest"] for item in records]
        assert sorted(subjects.count(subject) for subject in set(subjects)) == [1, 2]
        index = (await db.tamper_events.index_information())["tamper_expires_ttl"]
        assert index["key"] == [("expires_at", 1)] and index["expireAfterSeconds"] == 0
    run_scenario(scenario)


def test_live_mail_send_budget_is_shared_across_workers_and_retries():
    """Synthetic transport only; no actual provider, network delivery or deployed quota."""
    from app.services.mail_budget import MailSendBudget
    from app.services.brevo_smtp import BrevoMailer, render_message

    async def scenario(db):
        await create_indexes(db)
        sent = []
        async def fake_send(message, **kwargs):
            sent.append(1)
            return {}, "accepted"
        budgets = [MailSendBudget(db, per_hour=3, per_day=5) for _ in range(12)]
        mailers = [BrevoMailer(username="synthetic", password="synthetic", sender="sender@example.com",
                               send=fake_send, budget=budget) for budget in budgets]
        message = render_message(sender="sender@example.com", recipient="recipient@example.com",
                                 template="signup_welcome", values={"name": "Synthetic"})
        results = await asyncio.gather(*(mailer.send_once(message, "recipient@example.com", 10) for mailer in mailers))
        assert results.count("accepted") == 3
        assert results.count("failed") == 9 and len(sent) == 3
        assert await db.rate_limit_windows.count_documents({"_id": {"$in": ["firangi:mail:attempts:hour:v1", "firangi:mail:attempts:day:v1"]}}) == 2
    run_scenario(scenario)


def test_live_mail_daily_budget_is_shared_across_synthetic_message_types():
    """Real shared windows and fake transport; not provider-side quota enforcement."""
    from app.services.mail_budget import MailSendBudget
    from app.services.brevo_smtp import BrevoMailer, render_message

    async def scenario(db):
        await create_indexes(db)
        sends = []
        async def fake_send(message, **kwargs):
            sends.append(str(message["Subject"]))
            return {}, "accepted"
        samples = [
            ("signup_otp", {"name": "Synthetic", "otp": "012345", "expires_minutes": 10}),
            ("password_reset_otp", {"name": "Synthetic", "otp": "123456", "expires_minutes": 10}),
            ("session_transfer_otp", {"name": "Synthetic", "otp": "234567", "expires_minutes": 10}),
            ("owner_2fa_otp", {"name": "Synthetic", "otp": "345678", "expires_minutes": 10}),
        ]
        # One earlier daily reservation models traffic from an earlier hour.
        seed = MailSendBudget(db, per_hour=2, per_day=2)
        assert (await seed._store.hit("firangi:mail:attempts:day:v1", seed._day)).allowed
        async def attempt(template, values):
            mailer = BrevoMailer(username="synthetic", password="synthetic", sender="sender@example.com",
                send=fake_send, budget=MailSendBudget(db, per_hour=2, per_day=2))
            message = render_message(sender="sender@example.com", recipient="recipient@example.com", template=template, values=values)
            return await mailer.send_once(message, "recipient@example.com", 10)
        results = await asyncio.gather(*(attempt(template, values) for template, values in samples))
        assert results.count("accepted") == 1 and results.count("failed") == 3 and len(sends) == 1
        hour = await db.rate_limit_windows.find_one({"_id": "firangi:mail:attempts:hour:v1"})
        day = await db.rate_limit_windows.find_one({"_id": "firangi:mail:attempts:day:v1"})
        assert len(hour["events"]) == 2 and len(day["events"]) == 2
        for record in (hour, day):
            assert set(record) == {"_id", "events", "observed_at", "last_allowed", "expires_at"}
    run_scenario(scenario)


@pytest.mark.parametrize("bad", ["2000-01-01", [datetime(2000, 1, 1, tzinfo=timezone.utc)], 0, False])
def test_live_reset_cooldown_rejects_malformed_bson_timestamp(bad):
    """Real BSON type ordering must not turn a malformed timestamp into an elapsed cooldown."""
    from test_login import EMAIL, user_record
    from test_password_reset import svc
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        user = user_record()
        user["reset_otp_sent_at"] = bad
        await db.users.insert_one(user)
        queue = FakeQueue()
        service = svc(db, queue)
        try:
            await service.request(email=EMAIL)
            assert not queue.jobs and await db.email_otps.count_documents({}) == 0
            saved = await db.users.find_one({"_id": user["_id"]})
            assert saved["reset_otp_generation"] == 0 and saved["reset_otp_sent_at"] == bad
            # Legitimate elapsed server timestamp restores the documented flow.
            await db.users.update_one({"_id": user["_id"]}, [{"$set": {"reset_otp_sent_at": {"$subtract": ["$$NOW", 61000]}}}])
            await service.request(email=EMAIL)
            await service.request(email=EMAIL)
            assert len(queue.jobs) == 1 and await db.email_otps.count_documents({}) == 1
        finally:
            await service.close()
    run_scenario(scenario)


@pytest.mark.parametrize("bad", ["2000-01-01", [datetime(2000, 1, 1, tzinfo=timezone.utc)], 0, False])
def test_live_transfer_cooldown_rejects_malformed_bson_timestamp(bad):
    """Snapshot precedes mutation, modeling a stale but previously valid authenticated user."""
    from app.models.user import User
    from test_login import user_record
    from test_session_transfer import service
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        user = user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                           session_expires_at=datetime.now(timezone.utc) + timedelta(minutes=20),
                           session_started_at=datetime.now(timezone.utc), session_phone_label="My phone")
        snapshot = User.model_validate(user)
        user["transfer_otp_sent_at"] = bad
        await db.users.insert_one(user)
        queue = FakeQueue()
        worker = service(db, queue)
        await worker.start(snapshot)
        assert not queue.jobs and await db.email_otps.count_documents({}) == 0
        saved = await db.users.find_one({"_id": user["_id"]})
        assert saved["transfer_otp_generation"] == 0 and saved["transfer_otp_sent_at"] == bad
        await db.users.update_one({"_id": user["_id"]}, [{"$set": {"transfer_otp_sent_at": {"$subtract": ["$$NOW", 61000]}}}])
        await worker.start(snapshot)
        await worker.start(snapshot)
        assert len(queue.jobs) == 1 and await db.email_otps.count_documents({}) == 1
    run_scenario(scenario)


@pytest.mark.parametrize("bad", ["2000-01-01", [datetime(2000, 1, 1, tzinfo=timezone.utc)], 0, False])
def test_live_owner_cooldown_rejects_malformed_bson_timestamp(bad):
    from app.models.owner import Owner
    from test_owner_login import FakeQueue, make_service, owner_record

    async def scenario(db):
        await create_indexes(db)
        owner = owner_record(twofa=True)
        snapshot = Owner.model_validate(owner)
        owner["owner_otp_sent_at"] = bad
        await db.owner_config.insert_one(owner)
        queue = FakeQueue()
        service = make_service(db, queue)
        try:
            await service.login(snapshot)
            assert not queue.jobs and await db.email_otps.count_documents({}) == 0
            saved = await db.owner_config.find_one({"_id": "primary"})
            assert saved["owner_otp_generation"] == 0 and saved["owner_otp_sent_at"] == bad
            await db.owner_config.update_one({"_id": "primary"}, [{"$set": {"owner_otp_sent_at": {"$subtract": ["$$NOW", 61000]}}}])
            await service.login(snapshot)
            # A stale authenticated snapshot cannot authorize another generation.
            await service.login(snapshot)
            assert len(queue.jobs) == 1 and await db.email_otps.count_documents({}) == 1
        finally:
            await service.close()
    run_scenario(scenario)


@pytest.mark.parametrize("field,value", [
    ("email", ["test@example.com"]), ("email_verified", [True]), ("is_banned", [False]),
    ("reset_otp_generation", False), ("reset_otp_generation", [0]),
])
def test_live_reset_cooldown_rejects_malformed_bson_eligibility(field, value):
    from test_login import EMAIL, user_record
    from test_password_reset import svc
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        user = user_record()
        user[field] = value
        await db.users.insert_one(user)
        queue = FakeQueue()
        service = svc(db, queue)
        try:
            await service.request(email=EMAIL)
            assert not queue.jobs and await db.email_otps.count_documents({}) == 0
            saved = await db.users.find_one({"_id": user["_id"]})
            assert saved[field] == value
        finally:
            await service.close()
    run_scenario(scenario)


@pytest.mark.parametrize("field", ["email", "password_hash", "email_verified", "is_banned",
                                   "session_version", "active_session_id", "session_expires_at"])
def test_live_stale_transfer_snapshot_rejects_array_identity_fields(field):
    """Mongo scalar equality can match arrays; neither start nor confirmation may do so."""
    from app.models.user import User
    from test_login import user_record
    from test_session_transfer import service
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        user = user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                           session_expires_at=datetime.now(timezone.utc) + timedelta(minutes=20),
                           session_started_at=datetime.now(timezone.utc), session_phone_label="My phone")
        await db.users.insert_one(user)
        snapshot = User.model_validate(user)
        queue = FakeQueue()
        worker = service(db, queue)
        await db.users.update_one({"_id": user["_id"]}, {"$set": {field: [user[field]]}})
        await worker.start(snapshot)
        assert not queue.jobs and await db.email_otps.count_documents({}) == 0
        await db.users.update_one({"_id": user["_id"]}, {"$set": {field: user[field]}})
        await worker.start(snapshot)
        assert len(queue.jobs) == 1
        code = queue.jobs[0]["values"]["otp"]
        await db.users.update_one({"_id": user["_id"]}, {"$set": {field: [user[field]]}})
        assert await worker.confirm(snapshot, otp=code, phone_label="Other phone") is None
        otp = await db.email_otps.find_one({"purpose": "session_transfer"})
        assert otp["attempts"] == 0 and otp.get("used_at") is None and len(queue.jobs) == 1
        await db.users.update_one({"_id": user["_id"]}, {"$set": {field: user[field]}})
        assert await worker.confirm(snapshot, otp=code, phone_label="Other phone") is not None
        assert len(queue.jobs) == 2
    run_scenario(scenario)


@pytest.mark.parametrize("flow", ["signup", "reset", "transfer", "owner"])
def test_live_otp_cooldown_shared_across_service_instances(flow):
    """Two in-process workers, real replica transactions, fake queue and artificially aged time."""
    from app.models.owner import Owner
    from app.models.user import User
    from test_login import EMAIL, user_record
    from test_owner_login import make_service as owner_service, owner_record
    from test_password_reset import svc as reset_service
    from test_session_transfer import service as transfer_service
    from test_signup_resend import make_service as resend_service
    from test_signup_verification import FakeQueue, records

    async def scenario(db):
        await create_indexes(db)
        queue = FakeQueue()
        closeables = []
        if flow == "signup":
            user, _ = records()
            now = datetime.now(timezone.utc)
            user.update(created_at=now - timedelta(minutes=2),
                        signup_otp_sent_at=now - timedelta(minutes=2),
                        unverified_expires_at=now + timedelta(hours=1))
            await db.users.insert_one(user)
            workers = [resend_service(db, queue), resend_service(db, queue)]
            async def attempt(worker): await worker.resend(email=EMAIL)
            collection, identity, timestamp, generation = db.users, {"_id": user["_id"]}, "signup_otp_sent_at", "signup_otp_generation"
        elif flow == "reset":
            user = user_record()
            await db.users.insert_one(user)
            workers = [reset_service(db, queue), reset_service(db, queue)]
            closeables = workers
            async def attempt(worker): await worker.request(email=EMAIL)
            collection, identity, timestamp, generation = db.users, {"_id": user["_id"]}, "reset_otp_sent_at", "reset_otp_generation"
        elif flow == "transfer":
            user = user_record(active_session_id=str(uuid.uuid4()), session_version=3,
                               session_expires_at=datetime.now(timezone.utc) + timedelta(minutes=20),
                               session_started_at=datetime.now(timezone.utc), session_phone_label="My phone")
            await db.users.insert_one(user)
            snapshot = User.model_validate(user)
            workers = [transfer_service(db, queue), transfer_service(db, queue)]
            async def attempt(worker): await worker.start(snapshot)
            collection, identity, timestamp, generation = db.users, {"_id": user["_id"]}, "transfer_otp_sent_at", "transfer_otp_generation"
        else:
            owner = owner_record(twofa=True)
            await db.owner_config.insert_one(owner)
            workers = [owner_service(db, queue), owner_service(db, queue)]
            closeables = workers
            async def attempt(worker):
                # Independent workers each authenticate an equivalent current snapshot.
                await worker.login(Owner.model_validate(await db.owner_config.find_one({"_id": "primary"})))
            collection, identity, timestamp, generation = db.owner_config, {"_id": "primary"}, "owner_otp_sent_at", "owner_otp_generation"
        try:
            await asyncio.gather(*(attempt(workers[index % 2]) for index in range(6)))
            assert len(queue.jobs) == 1 and await db.email_otps.count_documents({}) == 1
            assert (await collection.find_one(identity))[generation] == 1
            await attempt(workers[0])
            assert len(queue.jobs) == 1
            await collection.update_one(identity, [{"$set": {timestamp: {"$subtract": ["$$NOW", 61000]}}}])
            await asyncio.gather(*(attempt(workers[index % 2]) for index in range(6)))
            assert len(queue.jobs) == 2 and await db.email_otps.count_documents({}) == 2
            assert (await collection.find_one(identity))[generation] == 2
        finally:
            for worker in closeables:
                await worker.close()
    run_scenario(scenario)


def test_live_authenticated_catalog_filters_public_scalar_plans_and_revoked_session():
    """Disposable Mongo and in-process HTTP; synthetic plans, no payments or entitlements."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.plan_catalog import PlanCatalog
    from test_active_session import active_record, token_for
    from test_login import SECRET
    from test_plan_catalog import example

    async def scenario(db):
        await create_indexes(db)
        user = active_record()
        await db.users.insert_one(user)
        valid = example(); inactive = example(1); inactive["is_active"] = False
        hidden = example(2); hidden["is_public"] = False
        owner = example(3)
        malformed = example(1); malformed.update(plan_id="array-flag", is_public=[True])
        await db.plans.insert_many([valid, inactive, hidden, owner, malformed])
        app = create_app(Settings(_env_file=None, plan_catalog_enabled=True))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.plan_catalog = PlanCatalog(db)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            assert (await client.get("/plans")).status_code == 401
            assert (await client.get("/plans", headers={"Authorization": "Bearer " + token_for(user, role="owner")})).status_code == 401
            headers = {"Authorization": "Bearer " + token_for(user)}
            response = await client.get("/plans", headers=headers)
            assert response.status_code == 200
            assert response.json() == {"plans": [{"plan_id": "starter", "name": "Firangi Starter", "price_inr": 20,
                                                  "billing_interval": "month"}],
                                       "purchase_available": False, "quota_enforced": False}
            assert response.headers["cache-control"] == "no-store" and user["email"] not in response.text
            await db.users.update_one({"_id": user["_id"]}, {"$inc": {"session_version": 1}})
            rejected = await client.get("/plans", headers=headers)
            assert rejected.status_code == 401 and rejected.json()["error"]["code"] == "SESSION_REVOKED"
            assert "starter" not in rejected.text
    run_scenario(scenario)


def test_live_catalog_corrupt_public_document_fails_closed():
    from app.services.plan_catalog import CatalogUnavailable, PlanCatalog
    from test_active_session import active_record
    from test_plan_catalog import example
    from test_user_profile import principal

    async def scenario(db):
        await create_indexes(db)
        good = example(); bad = example(1); bad["display_name"] = "bad\u202ename"
        await db.plans.insert_many([good, bad])
        with pytest.raises(CatalogUnavailable): await PlanCatalog(db).list_public(principal(active_record()))
        await db.plans.delete_many({})
        assert await PlanCatalog(db).list_public(principal(active_record())) == []
    run_scenario(scenario)


def test_live_examples_do_not_unlock_agent_or_create_billing_records():
    """Disposable DB + in-process HTTP; caller claims are not real payment or quota."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.billing_preview import QuotaEstimate, QuotaLimits, QuotaUsage, preview_quota
    from app.services.ledger_preview import ExampleRow, ExampleStatus, summarize_examples
    from test_active_session import active_record, token_for
    from test_login import SECRET

    async def scenario(db):
        await create_indexes(db)
        user = active_record()
        await db.users.insert_one(user)
        before = await db.users.find_one({"_id": user["_id"]})
        result = preview_quota(QuotaLimits(9, 9, 9, 9), QuotaUsage(0, 0, 0), QuotaEstimate(1, 1, 1, 1), same_period=True)
        summary = summarize_examples((ExampleRow(ExampleStatus.APPROVED, 100),), supplied_cost_paise=0)
        app = create_app(Settings(_env_file=None))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"Authorization": "Bearer " + token_for(user)}
            data = {"quota_preview": result.value, "approved_amount_paise": summary.approved_amount_paise,
                    "payment_verified": True, "owner": True}
            for path in ("/agent/chat", "/agent/step"):
                response = await client.post(path, headers=headers, json=data)
                assert response.status_code == 503 and response.json()["error"]["code"] == "AGENT_GUARDS_UNAVAILABLE"
            for path in ("/billing/orders", "/billing/redeem", "/owner/orders/example/approve"):
                assert (await client.post(path, headers=headers, json=data)).status_code == 404
        for collection in ("plan_orders", "activation_codes", "agent_usage", "usage_logs"):
            assert await db[collection].count_documents({}) == 0
        after = await db.users.find_one({"_id": user["_id"]})
        before.pop("session_last_activity_at", None)
        after.pop("session_last_activity_at", None)
        assert before == after
    run_scenario(scenario)


def test_live_http_profile_is_user_scoped_read_only_and_revocation_checked():
    """Real disposable Mongo with in-process HTTP; no actual deployed service or mail."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.user_profile import UserProfileService
    from test_active_session import active_record, token_for
    from test_login import SECRET

    async def scenario(db):
        await create_indexes(db)
        first = active_record()
        second = active_record()
        second.update(email="other-person@example.com", name="Other Example", language_pref="hi")
        await db.users.insert_many([first, second])
        app = create_app(Settings(_env_file=None))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.user_profile_service = UserProfileService(db)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            one = {"Authorization": "Bearer " + token_for(first)}
            two = {"Authorization": "Bearer " + token_for(second)}
            owner = {"Authorization": "Bearer " + token_for(first, role="owner")}
            assert (await client.get("/auth/profile")).status_code == 401
            assert (await client.get("/auth/profile", headers=owner)).status_code == 401
            result = await client.get("/auth/profile", headers=one, params={"email": second["email"]})
            assert result.status_code == 200 and result.json() == {"name": first["name"], "email": first["email"], "language_pref": first["language_pref"]}
            assert result.headers["cache-control"] == "no-store"
            assert second["email"] not in result.text and first["mobile"] not in result.text and "password_hash" not in result.text
            result = await client.get("/auth/profile", headers=two)
            assert result.status_code == 200 and result.json() == {"name": "Other Example", "email": second["email"], "language_pref": "hi"}
            assert (await client.patch("/auth/profile", headers=one, json={"name": "Injected"})).status_code == 405
            assert (await db.users.find_one({"_id": first["_id"]}))["name"] == first["name"]
            await db.users.update_one({"_id": first["_id"]}, {"$inc": {"session_version": 1}})
            revoked = await client.get("/auth/profile", headers=one)
            assert revoked.status_code == 401 and revoked.json()["error"]["code"] == "SESSION_REVOKED"
            assert first["email"] not in revoked.text and first["name"] not in revoked.text
            assert (await client.get("/auth/profile", headers=two)).status_code == 200
    run_scenario(scenario)


def test_live_signup_login_profile_logout_http_integration():
    """Synthetic signup/mail queue + real Mongo and in-process HTTP, not live SMTP or TLS."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from app.services.login import LoginService
    from app.services.logout import LogoutService
    from app.services.signup import SignupService
    from app.services.signup_verification import SignupVerificationService
    from app.services.user_profile import UserProfileService
    from test_login import SECRET
    from test_signup import BODY
    from test_signup_verification import FakeQueue

    async def scenario(db):
        await create_indexes(db)
        queue = FakeQueue()
        secret = SecretStr(SECRET)
        signup, login = SignupService(db, queue, secret=secret), LoginService(db, secret=secret)
        app = create_app(Settings(_env_file=None))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        app.state.signup_service = signup
        app.state.signup_verification = SignupVerificationService(db, queue, secret=secret)
        app.state.login_service = login
        app.state.active_session_guard = ActiveSessionGuard(db, secret=secret)
        app.state.user_profile_service = UserProfileService(db)
        app.state.logout_service = LogoutService(db)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                accepted = await client.post("/auth/signup", json=BODY)
                assert accepted.status_code == 202 and len(queue.jobs) == 1
                code = queue.jobs[0]["values"]["otp"]  # Captured by a fake queue; no provider.
                assert code not in accepted.text
                email = BODY["email"].lower()
                verified = await client.post("/auth/signup/verify", json={"email": email, "otp": code, "phone_label": "My phone"})
                assert verified.status_code == 200
                first_token = verified.json()["access_token"]
                headers = {"Authorization": "Bearer " + first_token}
                result = await client.get("/auth/profile", headers=headers)
                assert result.status_code == 200 and result.json() == {"name": "Asha", "email": email, "language_pref": "hi-IN"}
                assert result.headers["cache-control"] == "no-store" and BODY["password"] not in result.text
                assert (await client.post("/auth/logout", headers=headers)).status_code == 204
                assert (await client.get("/auth/profile", headers=headers)).status_code == 401
                logged_in = await client.post("/auth/login", json={"email": email, "password": BODY["password"], "phone_label": "My phone"})
                assert logged_in.status_code == 200
                second = {"Authorization": "Bearer " + logged_in.json()["access_token"]}
                assert (await client.get("/auth/profile", headers=second)).status_code == 200
                assert (await client.get("/auth/profile", headers=headers)).status_code == 401
        finally:
            await signup.close()
            await login.close()
    run_scenario(scenario)


def test_live_calculator_authorization_privacy_and_revocation():
    """Disposable Mongo plus in-process HTTP; no deployed TLS, billing or provider."""
    import httpx
    from pydantic import SecretStr
    from app.config import Settings
    from app.core.active_session import ActiveSessionGuard
    from app.core.rate_limiter import RateLimiter
    from app.main import create_app
    from test_active_session import active_record, token_for
    from test_login import SECRET

    async def scenario(db):
        await create_indexes(db)
        user = active_record()
        await db.users.insert_one(user)
        app = create_app(Settings(_env_file=None))
        app.state.active_session_guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
        app.state.rate_limiter = RateLimiter(db, secret=SECRET)
        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        samples = [
            ({"kind": "arithmetic", "language": "en", "expression": "(2+3)*4"}, "20"),
            ({"kind": "linear", "language": "en", "a": "2", "b": "4", "c": "10"}, "3"),
            ({"kind": "percentage", "language": "hi", "part": "1", "whole": "4"}, "25%"),
            ({"kind": "gst", "language": "en", "amount": "100", "rate_percent": "18", "inclusive": False}, "118.00"),
            ({"kind": "emi", "language": "en", "principal": "1200", "annual_rate_percent": "0", "months": 12}, "100.00"),
        ]
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"Authorization": "Bearer " + token_for(user)}
            owner = {"Authorization": "Bearer " + token_for(user, role="owner")}
            assert (await client.post("/tools/math", json=samples[0][0])).status_code == 401
            assert (await client.post("/tools/math", headers=owner, json=samples[0][0])).status_code == 401
            for payload, expected in samples:
                response = await client.post("/tools/math", headers=headers, json=payload)
                assert response.status_code == 200 and response.json()["answer"] == expected
                assert response.headers["cache-control"] == "no-store" and user["email"] not in response.text
            unsupported = await client.post("/tools/math", headers=headers,
                                            json={"kind": "arithmetic", "language": "en", "expression": "1/0"})
            assert unsupported.status_code == 400 and "1/0" not in unsupported.text
            await db.users.update_one({"_id": user["_id"]}, {"$inc": {"session_version": 1}})
            revoked = await client.post("/tools/math", headers=headers, json=samples[0][0])
            assert revoked.status_code == 401 and revoked.json()["error"]["code"] == "SESSION_REVOKED"
            assert "answer" not in revoked.json() and "steps" not in revoked.json()
        for collection in ("agent_usage", "usage_logs", "plan_orders", "activation_codes"):
            assert await db[collection].count_documents({}) == 0
        stored = await db.users.find_one({"_id": user["_id"]})
        for key in ("name", "email", "password_hash", "mobile", "language_pref"):
            assert stored[key] == user[key]
        assert not ({"math", "calculation", "expression", "history"} & stored.keys())
    run_scenario(scenario)
