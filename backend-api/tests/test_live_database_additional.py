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
        deadline = asyncio.get_running_loop().time() + 150
        while True:
            remaining = [name for name in documents if await db[name].find_one({"_id": "expired"}) is not None]
            if not remaining:
                break
            if asyncio.get_running_loop().time() >= deadline:
                pytest.fail("TTL monitor did not remove expired synthetic records: " + ", ".join(remaining))
            await asyncio.sleep(2)
        for name in documents:
            assert await db[name].find_one({"_id": "future"}) is not None
        assert await db.users.find_one({"_id": "verified"}) is not None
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
