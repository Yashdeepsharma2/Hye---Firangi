"""Phase 06 bootstrap tests. Live MongoDB test is opt-in and isolated."""

import asyncio
import copy
import os
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import OperationFailure

from app.core.security import verify_password
from app.db.mongo import create_indexes
from app.db.seed import PLAN_DEFAULTS, SeedError, SeedSettings, seed_database, seed_plans
from app.models import AppRelease, Owner, Plan

PASSWORD = "test-only-initial-password"


def run(coro):
    return asyncio.run(coro)


def config(**overrides):
    values = {"owner_email": "Owner@Example.com", "owner_initial_password": PASSWORD,
              "owner_alert_email": "Alerts@Example.com"}
    values.update(overrides)
    return SeedSettings(_env_file=None, **values)


def matches(document, query):
    for field, value in query.items():
        if isinstance(value, dict) and "$ne" in value:
            if document.get(field) == value["$ne"]:
                return False
        elif document.get(field) != value:
            return False
    return True


class FakeCollection:
    def __init__(self):
        self.documents = []
        self.fail_next = False

    async def find_one(self, query):
        for doc in self.documents:
            if matches(doc, query):
                return copy.deepcopy(doc)
        return None

    async def update_one(self, query, update, upsert=False):
        assert upsert and set(update) == {"$setOnInsert"}
        if self.fail_next:
            self.fail_next = False
            raise OperationFailure("simulated failure")
        for doc in self.documents:
            if matches(doc, query):
                return SimpleNamespace(upserted_id=None)
        doc = {**query, **copy.deepcopy(update["$setOnInsert"])}
        doc.setdefault("_id", str(uuid.uuid4()))
        self.documents.append(doc)
        return SimpleNamespace(upserted_id=doc["_id"])


class FakeDatabase:
    def __init__(self):
        self.collections = {}

    def __getitem__(self, name):
        return self.collections.setdefault(name, FakeCollection())


def test_seed_creates_owner_settings_and_unpublished_release():
    async def exercise():
        db = FakeDatabase()
        settings = config()
        assert PASSWORD not in repr(settings)
        result = await seed_database(db, settings)
        assert result.owner_created and result.settings_created and result.release_created
        assert result.plans_created == 4
        owner = await db["owner_config"].find_one({"_id": "primary"})
        assert owner["email"] == "owner@example.com" and owner["alert_email"] == "alerts@example.com"
        assert owner["is_owner"] is True and owner["unlimited_quota"] is True
        assert owner["password_hash"].startswith("$argon2id$")
        assert PASSWORD not in str(owner) and verify_password(PASSWORD, owner["password_hash"])
        assert Owner.model_validate(owner).to_mongo()["password_hash"] == owner["password_hash"]
        app = await db["app_settings"].find_one({"_id": "global"})
        assert app["app_display_name"] == "Firangi" and app["wake_phrase"] == "Hey Firangi"
        assert app["active_gemini_model"] == "gemini-3.5-flash-lite"
        assert app["maintenance"] is False and app["strict_single_session"] is True
        assert app["upi_id"] == "" and app["upi_qr_image_url"] == ""
        release = await db["app_releases"].find_one({"version_code": 0})
        assert release["is_published"] is False and release["github_release_apk_url"] is None
        assert release["expected_apk_sha256"] is None and release["min_required_version"] == 0
        assert AppRelease.model_validate(release).to_mongo()["is_published"] is False
        for plan in db["plans"].documents:
            assert Plan.model_validate(plan).to_mongo()["plan_id"] == plan["plan_id"]
    run(exercise())


def test_reseed_is_idempotent_and_preserves_modified_settings_and_password():
    async def exercise():
        db = FakeDatabase()
        await seed_database(db, config())
        owner = db["owner_config"].documents[0]
        previous_hash = owner["password_hash"]
        db["app_settings"].documents[0]["maintenance"] = True
        db["app_settings"].documents[0]["upi_id"] = "shop@bank"
        db["app_releases"].documents[0]["release_notes"] = "manually edited"
        starter = next(plan for plan in db["plans"].documents if plan["plan_id"] == "starter")
        starter["price_inr"] = 21
        starter["monthly_quotas"]["tasks"] = 99
        result = await seed_database(db, config(owner_initial_password="", owner_alert_email="other@example.com"))
        assert not result.owner_created and not result.settings_created and not result.release_created
        assert result.plans_created == 0
        assert starter["price_inr"] == 21 and starter["monthly_quotas"]["tasks"] == 99
        assert owner["password_hash"] == previous_hash and owner["alert_email"] == "alerts@example.com"
        assert db["app_settings"].documents[0]["maintenance"] is True
        assert db["app_settings"].documents[0]["upi_id"] == "shop@bank"
        assert db["app_releases"].documents[0]["release_notes"] == "manually edited"
        assert all(len(db[name].documents) == 1 for name in ("owner_config", "app_settings", "app_releases"))
    run(exercise())


def test_plan_defaults_prices_caps_visibility_and_owner_unlimited():
    async def exercise():
        db = FakeDatabase()
        result = await seed_database(db, config())
        assert result.plans_created == 4
        plans = {doc["plan_id"]: doc for doc in db["plans"].documents}
        assert set(plans) == {"starter", "pro", "ultra", "owner"}
        for name, price, tasks, input_tokens, output_tokens, camera, pdf, steps in (
            ("starter", 20, 50, 100000, 10000, 5, 3, 8),
            ("pro", 40, 100, 200000, 20000, 10, 6, 12),
            ("ultra", 60, 150, 300000, 30000, 15, 9, 16),
        ):
            plan, quota = plans[name], plans[name]["monthly_quotas"]
            assert plan["price_inr"] == price and plan["billing_interval"] == "month"
            assert plan["is_public"] is True and plan["is_owner_only"] is False and plan["unlimited"] is False
            assert plan["is_active"] is False  # Do not offer plans before billing/quota enforcement exists.
            assert quota == {"tasks": tasks, "flash_lite_input_tokens": input_tokens,
                             "flash_lite_output_tokens": output_tokens, "pro_input_tokens": 0,
                             "pro_output_tokens": 0, "camera_requests": camera, "pdf_requests": pdf}
            assert plan["max_steps_per_task"] == steps
        owner = plans["owner"]
        assert owner["price_inr"] == 0 and owner["is_public"] is False and owner["is_owner_only"] is True
        assert owner["is_active"] is False
        assert owner["unlimited"] is True and owner["max_steps_per_task"] is None
        assert all(value is None for value in owner["monthly_quotas"].values())
    run(exercise())


def test_plan_seed_recovers_missing_plan_without_overwriting_existing():
    async def exercise():
        db = FakeDatabase()
        await seed_database(db, config())
        plans = db["plans"].documents
        next(doc for doc in plans if doc["plan_id"] == "starter")["price_inr"] = 21
        plans[:] = [doc for doc in plans if doc["plan_id"] != "ultra"]
        result = await seed_database(db, config(owner_initial_password=""))
        assert result.plans_created == 1
        assert len(plans) == 4
        assert next(doc for doc in plans if doc["plan_id"] == "starter")["price_inr"] == 21
        assert next(doc for doc in plans if doc["plan_id"] == "ultra")["price_inr"] == 60
    run(exercise())


def test_previous_phase_seed_gains_missing_plans_without_owner_password():
    async def exercise():
        db = FakeDatabase()
        await seed_database(db, config())
        db["plans"].documents.clear()  # Model a database seeded before Phase 07.
        result = await seed_database(db, config(owner_initial_password=""))
        assert not result.owner_created and result.plans_created == 4
    run(exercise())


def test_owner_plan_must_not_be_public_or_non_owner_only():
    async def exercise():
        db = FakeDatabase()
        db["plans"].documents.append({"plan_id": "owner", "is_public": True, "is_owner_only": False})
        with pytest.raises(SeedError, match="owner plan is not restricted"):
            await seed_plans(db)
        assert len(db["plans"].documents) == 1
    run(exercise())


def test_plan_default_templates_are_not_mutated_by_seeded_data():
    async def exercise():
        first, second = FakeDatabase(), FakeDatabase()
        await seed_plans(first)
        next(doc for doc in first["plans"].documents if doc["plan_id"] == "starter")["monthly_quotas"]["tasks"] = 999
        await seed_plans(second)
        starter = next(doc for doc in second["plans"].documents if doc["plan_id"] == "starter")
        assert starter["monthly_quotas"]["tasks"] == 50
        assert next(doc for doc in PLAN_DEFAULTS if doc["plan_id"] == "starter")["monthly_quotas"]["tasks"] == 50
    run(exercise())


def test_new_owner_requires_password_and_change_of_owner_is_rejected():
    async def exercise():
        db = FakeDatabase()
        with pytest.raises(SeedError, match="OWNER_INITIAL_PASSWORD"):
            await seed_database(db, config(owner_initial_password=""))
        assert not db["owner_config"].documents and not db["app_settings"].documents
        await seed_database(db, config())
        snapshot = copy.deepcopy(db["owner_config"].documents)
        with pytest.raises(SeedError, match="different identity"):
            await seed_database(db, config(owner_email="another@example.com"))
        assert db["owner_config"].documents == snapshot
    run(exercise())


def test_existing_owner_with_missing_password_hash_is_rejected():
    async def exercise():
        db = FakeDatabase()
        db["owner_config"].documents.append({"_id": "primary", "email": "owner@example.com", "is_owner": True})
        with pytest.raises(SeedError, match="invalid configuration"):
            await seed_database(db, config())
        assert not db["app_settings"].documents
    run(exercise())


def test_legacy_owner_record_stops_seed_without_creating_new_owner():
    async def exercise():
        db = FakeDatabase()
        db["owner_config"].documents.append({"_id": "legacy", "email": "legacy@example.com"})
        with pytest.raises(SeedError, match="Unexpected owner"):
            await seed_database(db, config())
        assert len(db["owner_config"].documents) == 1 and not db["app_settings"].documents
    run(exercise())


@pytest.mark.parametrize("overrides", [
    {"owner_email": "bad-address"}, {"owner_alert_email": "not-an-email"},
    {"default_gemini_model": "bad model"}, {"upi_id": "not-an-address"},
    {"upi_qr_image_url": "http://example.com/qr.png"},
    {"upi_qr_image_url": "https://user:password@example.com/qr.png"},
    {"upi_qr_image_url": "https://example.com:bad/qr.png"},
    {"owner_initial_password": "weak"},
])
def test_invalid_configuration_fails_before_bootstrap_writes(overrides):
    async def exercise():
        db = FakeDatabase()
        with pytest.raises(SeedError):
            await seed_database(db, config(**overrides))
        assert all(not collection.documents for collection in db.collections.values())
    run(exercise())


def test_optional_verified_payment_details_are_seeded():
    async def exercise():
        db = FakeDatabase()
        await seed_database(db, config(upi_id="shop@bank", upi_qr_image_url="https://example.com/qr.png"))
        settings = await db["app_settings"].find_one({"_id": "global"})
        assert settings["upi_id"] == "shop@bank" and settings["upi_qr_image_url"] == "https://example.com/qr.png"
    run(exercise())


def test_partial_failure_can_be_resumed_without_replacing_owner():
    async def exercise():
        db = FakeDatabase()
        db["app_settings"].fail_next = True
        with pytest.raises(OperationFailure):
            await seed_database(db, config())
        original_hash = db["owner_config"].documents[0]["password_hash"]
        result = await seed_database(db, config(owner_initial_password=""))
        assert not result.owner_created and result.settings_created and result.release_created
        assert db["owner_config"].documents[0]["password_hash"] == original_hash
    run(exercise())


def test_concurrent_different_owner_seeds_cannot_replace_owner():
    async def exercise():
        db = FakeDatabase()
        results = await asyncio.gather(seed_database(db, config()),
                                       seed_database(db, config(owner_email="other@example.com")),
                                       return_exceptions=True)
        assert sum(isinstance(item, SeedError) for item in results) == 1
        assert len(db["owner_config"].documents) == 1
        assert len(db["app_settings"].documents) == 1
    run(exercise())


def test_cli_invalid_config_fails_before_connect_without_leaking_password():
    env = {**os.environ, "OWNER_EMAIL": "invalid", "OWNER_INITIAL_PASSWORD": PASSWORD}
    project = Path(__file__).resolve().parents[1]
    completed = subprocess.run([sys.executable, "-m", "app.db.seed"], cwd=project, env=env,
                               capture_output=True, text=True, timeout=10, check=False)
    assert completed.returncode == 1
    assert "OWNER_EMAIL" in completed.stderr
    assert PASSWORD not in completed.stdout + completed.stderr


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_seed_is_idempotent_on_isolated_database():
    async def exercise():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], serverSelectionTimeoutMS=3000, tz_aware=True)
        name = "firangi_phase06_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await client.admin.command("ping")
            await create_indexes(db)
            first = await seed_database(db, config())
            await db.app_settings.update_one({"_id": "global"}, {"$set": {"maintenance": True}})
            await db.plans.update_one({"plan_id": "starter"}, {"$set": {"price_inr": 21, "monthly_quotas.tasks": 99}})
            second = await seed_database(db, config(owner_initial_password=""))
            assert first.owner_created and first.settings_created and first.release_created and first.plans_created == 4
            assert not second.owner_created and not second.settings_created and not second.release_created and second.plans_created == 0
            assert (await db.app_settings.find_one({"_id": "global"}))["maintenance"] is True
            starter = await db.plans.find_one({"plan_id": "starter"})
            assert starter["price_inr"] == 21 and starter["monthly_quotas"]["tasks"] == 99
            plans = await db.plans.find({}).to_list(length=10)
            assert {plan["plan_id"] for plan in plans} == {"starter", "pro", "ultra", "owner"}
            assert all(plan["is_active"] is False for plan in plans)
            assert await db.owner_config.count_documents({}) == 1
            assert await db.app_releases.count_documents({}) == 1
            assert await db.plans.count_documents({}) == 4
            assert Owner.model_validate(await db.owner_config.find_one({"_id": "primary"})).id == "primary"
            assert AppRelease.model_validate(await db.app_releases.find_one({"version_code": 0})).is_published is False
            assert Plan.model_validate(await db.plans.find_one({"plan_id": "starter"})).price_inr == 21
        finally:
            try:
                await client.drop_database(name)
            finally:
                client.close()
    run(exercise())


@pytest.mark.parametrize("uri,target", [
    ("mongodb://localhost:27017/other", "firangi"),
    ("mongodb://localhost:27017/", "firangi"),
    ("mongodb://localhost:27017", "firangi"),
    ("mongodb://localhost:27017/admin", "admin"),
    ("mongodb://localhost:27017/Config", "Config"),
    ("mongodb://localhost:27017/local", "local"),
    ("mongodb://localhost:27017/firangi/extra", "firangi"),
    ("mongodb://localhost:27017/fir%61ngi", "firangi"),
    ("mongodb://localhost:27017/firangi#fragment", "firangi"),
    ("https://localhost:27017/firangi", "firangi"),
    ("mongodb://localhost:27017/firangi", ""),
    ("mongodb://localhost:27017/firangi", "Firangi"),
])
def test_seed_target_rejects_ambiguous_or_mismatched_uri(uri, target):
    from app.db.seed import _validate_seed_target
    with pytest.raises(SeedError) as error:
        _validate_seed_target(config(mongo_uri=uri, seed_target_database=target))
    assert uri not in str(error.value)


def test_seed_target_requires_explicit_uri_and_accepts_exact_named_database():
    from app.db.seed import _validate_seed_target
    with pytest.raises(SeedError):
        _validate_seed_target(config(seed_target_database="firangi"))
    _validate_seed_target(config(mongo_uri="mongodb://localhost:27017/firangi?replicaSet=rs0",
                                 seed_target_database="firangi"))
    _validate_seed_target(config(mongo_uri="mongodb+srv://user:password@cluster.example/firangi",
                                 seed_target_database="firangi"))


def test_seed_preflight_rejects_before_constructing_mongo_client(monkeypatch):
    from app.db.seed import _run
    def forbidden(*args, **kwargs):
        raise AssertionError("must not construct MongoDB client before target confirmation")
    monkeypatch.setattr("app.db.seed.MongoDatabase", forbidden)
    with pytest.raises(SeedError):
        run(_run(config(mongo_uri="mongodb://localhost:27017/other", seed_target_database="firangi")))
