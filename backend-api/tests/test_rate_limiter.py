"""Phase 09 rate-limit tests. Fake store mimics the atomic pipeline; live test is opt-in."""

import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument
from pymongo.errors import ConnectionFailure, DuplicateKeyError

from app.core.rate_limiter import (
    Decision, MongoWindowStore, Policy, RateLimiter, RateLimitUnavailable, Rule,
    _pipeline, enforce_rate_limit,
)
from app.db.mongo import create_indexes

SECRET = "test-rate-limit-secret-with-at-least-32-characters"


def run(coro):
    return asyncio.run(coro)


class FakeCollection:
    """Atomic test double; it is not a MongoDB aggregation engine."""
    def __init__(self):
        self.documents = {}
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.lock = asyncio.Lock()
        self.calls = []
        self.failure = None
        self.duplicate_once = False

    def with_options(self, **kwargs):
        assert kwargs["write_concern"].document == {"w": "majority"}
        return self

    async def find_one_and_update(self, query, pipeline, *, upsert, return_document):
        assert upsert and return_document == ReturnDocument.AFTER
        self.calls.append((copy.deepcopy(query), copy.deepcopy(pipeline)))
        if self.failure is not None:
            raise self.failure
        if self.duplicate_once:
            self.duplicate_once = False
            raise DuplicateKeyError("simulated race")
        async with self.lock:
            await asyncio.sleep(0)  # Exercise concurrent callers around the atomic operation.
            window_ms = pipeline[0]["$set"]["events"]["$filter"]["cond"]["$gt"][1]["$subtract"][1]
            limit = pipeline[1]["$set"]["last_allowed"]["$lt"][1]
            assert pipeline[0]["$set"]["observed_at"] == "$$NOW"
            assert pipeline[2]["$set"]["expires_at"] == {"$add": ["$$NOW", window_ms]}
            assert pipeline[2]["$set"]["events"]["$cond"][1] == {"$concatArrays": ["$events", ["$$NOW"]]}
            bucket = query["_id"]
            events = [t for t in self.documents.get(bucket, {}).get("events", [])
                      if t > self.now - timedelta(milliseconds=window_ms)]
            allowed = len(events) < limit
            if allowed:
                events.append(self.now)
            document = {"_id": bucket, "events": events, "observed_at": self.now,
                        "last_allowed": allowed, "expires_at": self.now + timedelta(milliseconds=window_ms)}
            self.documents[bucket] = document
            return copy.deepcopy(document)


class FakeDatabase:
    def __init__(self):
        self.collection = FakeCollection()

    def __getitem__(self, name):
        assert name == "rate_limit_windows"
        return self.collection


def limiter(db, *, ip_limit=100, email_limit=2, window=10):
    return RateLimiter(db, secret=SECRET, policies={"login": Policy(ip=Rule(ip_limit, window), email=Rule(email_limit, window))})


def test_sliding_window_and_retry_after():
    async def exercise():
        db = FakeDatabase()
        service = limiter(db)
        assert (await service.check("login", ip="203.0.113.4", email=" User@Example.com ")).allowed
        assert (await service.check("login", ip="203.0.113.4", email="user@example.com")).allowed
        denied = await service.check("login", ip="203.0.113.4", email="USER@example.com")
        assert not denied.allowed and denied.retry_after == 10
        db.collection.now += timedelta(seconds=9)
        assert (await service.check("login", ip="203.0.113.4", email="user@example.com")).retry_after == 1
        db.collection.now += timedelta(seconds=1)
        assert (await service.check("login", ip="203.0.113.4", email="user@example.com")).allowed
    run(exercise())


def test_lowered_limit_waits_for_enough_events_to_expire():
    async def exercise():
        db = FakeDatabase()
        original = limiter(db, email_limit=4)
        for _ in range(4):
            assert (await original.check("login", ip="192.0.2.1", email="a@example.com")).allowed
            db.collection.now += timedelta(seconds=1)
        stricter = limiter(db, email_limit=2)
        denied = await stricter.check("login", ip="192.0.2.1", email="a@example.com")
        assert not denied.allowed and denied.retry_after == 8
        db.collection.now += timedelta(seconds=8)
        assert (await stricter.check("login", ip="192.0.2.1", email="a@example.com")).allowed
    run(exercise())


def test_concurrent_email_limit_and_no_plaintext_bucket_identifiers():
    async def exercise():
        db = FakeDatabase()
        service = limiter(db, ip_limit=100, email_limit=5)
        results = await asyncio.gather(*(service.check("login", ip=f"192.0.2.{i + 1}", email="user@example.com")
                                         for i in range(30)))
        assert sum(result.allowed for result in results) == 5
        assert all(len(key) == 64 and "user@example.com" not in key and "192.0.2." not in key
                   for key in db.collection.documents)
        for document in db.collection.documents.values():
            assert set(document) == {"_id", "events", "observed_at", "last_allowed", "expires_at"}
    run(exercise())


def test_ip_limit_applies_across_emails_and_mapped_ipv6():
    async def exercise():
        db = FakeDatabase()
        service = limiter(db, ip_limit=2, email_limit=100)
        assert (await service.check("login", ip="192.0.2.1", email="a@example.com")).allowed
        assert (await service.check("login", ip="::ffff:192.0.2.1", email="b@example.com")).allowed
        denied = await service.check("login", ip="192.0.2.1", email="c@example.com")
        assert not denied.allowed
    run(exercise())


def test_invalid_email_still_consumes_ip_bucket():
    async def exercise():
        db = FakeDatabase()
        service = limiter(db, ip_limit=1, email_limit=10)
        with pytest.raises(ValueError):
            await service.check("login", ip="192.0.2.1", email="invalid-email")
        decision = await service.check("login", ip="192.0.2.1", email="a@example.com")
        assert not decision.allowed
    run(exercise())


def test_per_action_buckets_are_isolated():
    async def exercise():
        db = FakeDatabase()
        rules = {"login": Policy(Rule(1, 60), Rule(1, 60)), "otp_send": Policy(Rule(1, 60), Rule(1, 60))}
        service = RateLimiter(db, secret=SECRET, policies=rules)
        assert (await service.check("login", ip="192.0.2.1", email="a@example.com")).allowed
        assert not (await service.check("login", ip="192.0.2.1", email="a@example.com")).allowed
        assert (await service.check("otp_send", ip="192.0.2.1", email="a@example.com")).allowed
    run(exercise())


def test_pipeline_uses_server_time_and_ttl():
    pipe = _pipeline(Rule(3, 60))
    assert pipe[0]["$set"]["events"]["$filter"]["cond"] == {"$gt": ["$$event", {"$subtract": ["$$NOW", 60000]}]}
    assert pipe[1]["$set"]["last_allowed"] == {"$lt": [{"$size": "$events"}, 3]}
    assert pipe[2]["$set"]["expires_at"] == {"$add": ["$$NOW", 60000]}


def test_duplicate_upsert_retry_is_bounded():
    async def exercise():
        db = FakeDatabase()
        db.collection.duplicate_once = True
        result = await MongoWindowStore(db).hit("bucket", Rule(1, 60))
        assert result.allowed and len(db.collection.calls) == 2
    run(exercise())


def test_database_failure_and_invalid_response_fail_closed(caplog):
    async def exercise():
        db = FakeDatabase()
        db.collection.failure = ConnectionFailure("sensitive email or uri")
        with pytest.raises(RateLimitUnavailable) as error:
            await limiter(db).check("login", ip="192.0.2.1", email="user@example.com")
        assert "sensitive" not in str(error.value)
        class BrokenCollection:
            def with_options(self, **kwargs): return self
            async def find_one_and_update(self, *args, **kwargs):
                return {"last_allowed": True, "events": [], "observed_at": datetime.now(timezone.utc)}
        class BrokenDatabase:
            def __getitem__(self, name):
                return BrokenCollection()
        with pytest.raises(RateLimitUnavailable):
            await MongoWindowStore(BrokenDatabase()).hit("bucket", Rule(1, 60))
    run(exercise())
    assert "sensitive" not in caplog.text and "user@example.com" not in caplog.text


def test_timeout_fails_closed_without_automatic_retry():
    async def exercise():
        class Slow:
            calls = 0
            def with_options(self, **kwargs): return self
            async def find_one_and_update(self, *args, **kwargs):
                self.calls += 1
                await asyncio.sleep(1)
        slow = Slow()
        class DB:
            def __getitem__(self, name):
                return slow
        with pytest.raises(RateLimitUnavailable):
            await MongoWindowStore(DB(), timeout_seconds=0.01).hit("bucket", Rule(1, 60))
        assert slow.calls == 1
    run(exercise())


def test_invalid_policy_inputs_and_weak_secret_are_rejected():
    with pytest.raises(ValueError):
        Rule(0, 60)
    with pytest.raises(ValueError):
        Rule(1, 0)
    with pytest.raises(ValueError):
        RateLimiter(FakeDatabase(), secret="short")
    async def exercise():
        service = limiter(FakeDatabase())
        for action, ip, email in (("bad", "192.0.2.1", "a@example.com"),
                                  ("login", "not-an-ip", "a@example.com"),
                                  ("login", "192.0.2.1", "invalid-email")):
            with pytest.raises(ValueError):
                await service.check(action, ip=ip, email=email)
    run(exercise())


def test_http_guard_uses_socket_peer_not_forwarded_headers_and_returns_429_or_503():
    async def exercise():
        class Spy:
            async def check(self, action, *, ip, email):
                self.seen = (action, ip, email)
                return Decision(False, 42)
        spy = Spy()
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(rate_limiter=spy)),
                                  client=SimpleNamespace(host="192.0.2.1"),
                                  headers={"x-forwarded-for": "198.51.100.1"})
        with pytest.raises(HTTPException) as denied:
            await enforce_rate_limit(request, "login", email="a@example.com")
        assert denied.value.status_code == 429 and denied.value.headers["Retry-After"] == "42"
        assert spy.seen == ("login", "192.0.2.1", "a@example.com")
        request.app.state.rate_limiter = None
        with pytest.raises(HTTPException) as unavailable:
            await enforce_rate_limit(request, "login", email="a@example.com")
        assert unavailable.value.status_code == 503
    run(exercise())


def test_http_guard_returns_sanitized_503_for_store_failure_and_400_for_bad_input():
    async def exercise():
        db = FakeDatabase()
        db.collection.failure = ConnectionFailure("private database detail")
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(rate_limiter=limiter(db))),
                                  client=SimpleNamespace(host="192.0.2.1"))
        with pytest.raises(HTTPException) as unavailable:
            await enforce_rate_limit(request, "login", email="a@example.com")
        assert unavailable.value.status_code == 503
        assert "private" not in str(unavailable.value.detail)
        db.collection.failure = None
        with pytest.raises(HTTPException) as bad_input:
            await enforce_rate_limit(request, "login", email="not-an-email")
        assert bad_input.value.status_code == 400
    run(exercise())


def test_fastapi_guard_returns_retry_after_on_test_route():
    app = FastAPI()
    app.state.rate_limiter = limiter(FakeDatabase(), ip_limit=1, email_limit=1)

    @app.post("/test-guard")
    async def endpoint(request: Request):
        request.scope["client"] = ("192.0.2.1", 12345)
        await enforce_rate_limit(request, "login", email="a@example.com")
        return {"ok": True}

    with TestClient(app) as client:
        assert client.post("/test-guard").status_code == 200
        response = client.post("/test-guard")
        assert response.status_code == 429 and response.headers["Retry-After"] == "10"
        assert response.json()["detail"]["code"] == "RATE_LIMITED"


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_mongo_atomic_email_limit_and_ttl_index():
    async def exercise():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], serverSelectionTimeoutMS=3000, tz_aware=True)
        name = "firangi_phase09_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await client.admin.command("ping")
            await create_indexes(db)
            indexes = await db.rate_limit_windows.index_information()
            assert indexes["rate_limits_expires_ttl"]["expireAfterSeconds"] == 0
            service = RateLimiter(db, secret=SECRET, policies={"login": Policy(Rule(100, 60), Rule(2, 60))})
            decisions = await asyncio.gather(*(service.check("login", ip=f"192.0.2.{i+1}", email="a@example.com")
                                               for i in range(20)))
            assert sum(result.allowed for result in decisions) == 2
            assert all(not result.allowed or result.retry_after == 0 for result in decisions)
        finally:
            try:
                await client.drop_database(name)
            finally:
                client.close()
    run(exercise())
