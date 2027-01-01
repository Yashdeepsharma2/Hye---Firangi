"""Phase 03 MongoDB tests. Live test is opt-in and uses a temporary database."""

import asyncio
import os
import uuid
from collections import defaultdict

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, DuplicateKeyError, OperationFailure

from app.config import Settings
from app.core.security import consume_nonce, issue_nonce
from app.db.mongo import INDEXES, MongoDatabase, MongoStartupError, create_indexes, normalize_email
from app.main import create_app


def run(coro):
    return asyncio.run(coro)


class FakeCollection:
    def __init__(self, client, name):
        self.client = client
        self.name = name

    def with_options(self, **kwargs):
        assert kwargs["write_concern"].document == {"w": "majority"}
        return self

    async def create_index(self, keys, **kwargs):
        if self.client.index_failure:
            raise self.client.index_failure
        self.client.index_calls.append((self.name, keys, kwargs))


class FakeAdmin:
    def __init__(self, client):
        self.client = client

    async def command(self, command):
        assert command == "ping"
        self.client.pings += 1
        if self.client.pings <= self.client.fail_pings:
            raise ConnectionFailure("do-not-expose-secret")
        return {"ok": 1}


class FakeClient:
    def __init__(self, fail_pings=0, index_failure=None):
        self.fail_pings = fail_pings
        self.index_failure = index_failure
        self.admin = FakeAdmin(self)
        self.pings = 0
        self.closed = False
        self.index_calls = []
        self.database = defaultdict(lambda: None)

    def get_default_database(self, default):
        assert default == "firangi"
        return FakeDatabase(self)

    def close(self):
        self.closed = True


class FakeDatabase:
    def __init__(self, client):
        self.client = client

    def __getitem__(self, name):
        return FakeCollection(self.client, name)


def fake_factory(client, captured):
    def factory(uri, **kwargs):
        captured.append((uri, kwargs))
        return client
    return factory


def test_all_required_indexes_and_options():
    client = FakeClient()
    run(create_indexes(FakeDatabase(client)))
    calls = {(collection, options["name"]): (keys, options) for collection, keys, options in client.index_calls}
    assert len(calls) == sum(len(indexes) for indexes in INDEXES.values()) == 23
    assert calls[("users", "users_unverified_ttl")][0] == [("unverified_expires_at", 1)]
    assert calls[("users", "users_unverified_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("users", "users_unverified_ttl")][1]["partialFilterExpression"] == {"email_verified": False}
    assert calls[("rate_limit_windows", "rate_limits_expires_ttl")][0] == [("expires_at", 1)]
    assert calls[("rate_limit_windows", "rate_limits_expires_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("security_nonces", "nonces_expires_ttl")][0] == [("expires_at", 1)]
    assert calls[("security_nonces", "nonces_expires_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("integrity_nonces", "integrity_nonces_expires_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("tamper_events", "tamper_expires_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("tamper_events", "tamper_subject_created")][0] == [("subject_digest", 1), ("created_at", 1)]
    expected_unique = {
        ("users", "users_email_unique"): "email",
        ("owner_config", "owners_email_unique"): "email",
        ("plans", "plans_id_unique"): "plan_id",
        ("plan_orders", "orders_id_unique"): "order_id",
        ("activation_codes", "codes_hash_unique"): "code_hash",
        ("app_releases", "releases_version_unique"): "version_code",
    }
    for index, field in expected_unique.items():
        keys, options = calls[index]
        assert keys == [(field, 1)]
        assert options["unique"] is True
    assert calls[("email_otps", "otps_expires_ttl")][0] == [("expires_at", 1)]
    assert calls[("email_otps", "otps_expires_ttl")][1]["expireAfterSeconds"] == 0
    assert calls[("email_otps", "otps_email_purpose")][0] == [("email", 1), ("purpose", 1)]
    assert calls[("usage_logs", "usage_user_created")][0] == [("user_email", 1), ("created_at", 1)]
    assert calls[("agent_usage", "agent_usage_user_created")][0] == [("user_id", 1), ("created_at", 1)]
    assert calls[("agent_usage", "agent_usage_expires_ttl")][1]["expireAfterSeconds"] == 0
    for collection, name, field in (
        ("plan_orders", "orders_user_email", "user_email"),
        ("plan_orders", "orders_status", "status"),
        ("plan_orders", "orders_purchased_at", "purchased_at"),
        ("activation_codes", "codes_status", "status"),
        ("tamper_events", "tamper_created", "created_at"),
        ("tamper_events", "tamper_user_email", "user_email"),
    ):
        assert calls[(collection, name)][0] == [(field, 1)]


def test_connect_retries_transient_errors_and_closes():
    client, captured = FakeClient(fail_pings=2), []
    mongo = MongoDatabase("mongodb://local/firangi", attempts=3, retry_delay_seconds=0,
                          client_factory=fake_factory(client, captured))
    run(mongo.connect())
    assert client.pings == 3
    assert len(client.index_calls) == sum(len(indexes) for indexes in INDEXES.values())
    assert mongo.db is not None
    assert captured[0][1]["serverSelectionTimeoutMS"] == 3000
    assert captured[0][1]["tz_aware"] is True
    mongo.close()
    assert client.closed and mongo.db is None


def test_exhausted_retries_are_safe_and_close_client():
    client = FakeClient(fail_pings=4)
    mongo = MongoDatabase("mongodb://secret:password@local/firangi", attempts=2,
                          retry_delay_seconds=0, client_factory=fake_factory(client, []))
    with pytest.raises(MongoStartupError) as error:
        run(mongo.connect())
    assert client.pings == 2
    assert client.closed and mongo.db is None
    assert "secret" not in str(error.value) and "password" not in str(error.value)


def test_index_errors_are_not_retried_and_are_redacted():
    client = FakeClient(index_failure=OperationFailure("credential-sensitive detail"))
    mongo = MongoDatabase("mongodb://local/firangi", retry_delay_seconds=0,
                          client_factory=fake_factory(client, []))
    with pytest.raises(MongoStartupError) as error:
        run(mongo.connect())
    assert client.pings == 1 and client.closed
    assert "credential-sensitive" not in str(error.value)


def test_cancelled_startup_closes_client():
    client = FakeClient(index_failure=asyncio.CancelledError())
    mongo = MongoDatabase("mongodb://local/firangi", client_factory=fake_factory(client, []))
    with pytest.raises(asyncio.CancelledError):
        run(mongo.connect())
    assert client.closed and mongo.db is None


def test_email_normalization():
    assert normalize_email("  Test.User@Example.COM ") == "test.user@example.com"


def test_app_lifespan_connects_and_closes(monkeypatch):
    client = FakeClient()
    mongo = MongoDatabase("mongodb://local/firangi", client_factory=fake_factory(client, []))
    monkeypatch.setattr("app.main.MongoDatabase", lambda uri: mongo)
    app = create_app(Settings(_env_file=None))
    with TestClient(app) as http:
        assert app.state.mongo.db is not None
        assert http.get("/").status_code == 200
    assert app.state.mongo is None and client.closed


def test_app_lifespan_initializes_rate_limiter_only_with_secret(monkeypatch):
    client = FakeClient()
    mongo = MongoDatabase("mongodb://local/firangi", client_factory=fake_factory(client, []))
    monkeypatch.setattr("app.main.MongoDatabase", lambda uri: mongo)
    settings = Settings(_env_file=None, app_signing_secret="test-signing-secret-that-is-long-enough")
    app = create_app(settings)
    with TestClient(app):
        assert app.state.rate_limiter is not None
    assert app.state.rate_limiter is None and client.closed


def test_app_lifespan_starts_and_closes_configured_email_queue(monkeypatch):
    client = FakeClient()
    mongo = MongoDatabase("mongodb://local/firangi", client_factory=fake_factory(client, []))
    monkeypatch.setattr("app.main.MongoDatabase", lambda uri: mongo)
    settings = Settings(_env_file=None, brevo_smtp_user="smtp-user", brevo_smtp_pass="smtp-pass",
                        brevo_sender_email="sender@example.com", brevo_send_limit_per_hour=10, brevo_send_limit_per_day=100)
    app = create_app(settings)
    with TestClient(app):
        queue = app.state.mail_queue
        assert queue is not None and queue._worker is not None and not queue._worker.done()
    assert app.state.mail_queue is None and queue._worker is None and client.closed


def test_failed_app_startup_does_not_serve(monkeypatch):
    client = FakeClient(fail_pings=2)
    mongo = MongoDatabase("mongodb://local/firangi", attempts=1, retry_delay_seconds=0,
                          client_factory=fake_factory(client, []))
    monkeypatch.setattr("app.main.MongoDatabase", lambda uri: mongo)
    with pytest.raises(MongoStartupError):
        with TestClient(create_app(Settings(_env_file=None))):
            pytest.fail("Application must not start without a database")
    assert client.closed


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_mongo_indexes_and_uniqueness():
    async def exercise():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], serverSelectionTimeoutMS=3000)
        # Never drop a caller-provided database: generate a fresh name for this run.
        name = "firangi_phase03_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await client.admin.command("ping")
            await create_indexes(db)
            await create_indexes(db)  # idempotency
            info = await db.email_otps.index_information()
            assert info["otps_expires_ttl"]["expireAfterSeconds"] == 0
            nonce_indexes = await db.security_nonces.index_information()
            assert nonce_indexes["nonces_expires_ttl"]["expireAfterSeconds"] == 0
            nonce = await issue_nonce(db)
            results = await asyncio.gather(*(consume_nonce(db, nonce) for _ in range(20)))
            assert sum(results) == 1
            await db.users.insert_one({"email": normalize_email("Test@Example.com")})
            with pytest.raises(DuplicateKeyError):
                await db.users.insert_one({"email": normalize_email(" TEST@example.com ")})
        finally:
            try:
                await client.drop_database(name)
            finally:
                client.close()
    run(exercise())
