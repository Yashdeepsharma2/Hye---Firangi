"""Phase 10 health/error/log tests; real database integration is opt-in."""

import asyncio
import io
import json
import logging
import os
import traceback
import uuid

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from pymongo.errors import ConnectionFailure

from app.config import Settings
from app.core.errors import SafeErrorMiddleware
from app.core.logger import SafeJsonFormatter, get_logger
from app.main import create_app
from app.routes.health import read_health_data

CANARY = "private-password-otp-smtp-gemini-secret"


def run(coro):
    return asyncio.run(coro)


def published(version=5, minimum=3):
    return {"is_published": True, "version_code": version, "version_name": f"{version}.0",
            "min_required_version": minimum,
            "github_release_apk_url": f"https://github.com/example/repo/releases/download/v{version}/firangi.apk",
            "expected_apk_sha256": "a" * 64, "expected_cert_sha256": "b" * 64}


class FakeCollection:
    def __init__(self, database, name):
        self.database, self.name = database, name

    async def find_one(self, query, projection=None, *, sort=None):
        self.database.calls.append((self.name, query, projection, sort))
        if self.database.failure:
            raise ConnectionFailure(CANARY)
        if self.name == "app_settings":
            return self.database.settings
        if self.name == "app_releases":
            matches = [doc for doc in self.database.releases if doc.get("is_published") is True]
            return max(matches, key=lambda doc: doc.get("version_code", -1)) if matches else None
        raise AssertionError("unexpected collection")


class FakeDatabase:
    def __init__(self, *, maintenance=False, settings=None, releases=None, failure=False):
        self.settings = {"maintenance": maintenance} if settings is None else settings
        self.releases = releases or []
        self.failure = failure
        self.calls = []

    def __getitem__(self, name):
        return FakeCollection(self, name)


class FakeMongo:
    def __init__(self, database):
        self.db = None
        self._database = database
        self.closed = False

    async def connect(self):
        self.db = self._database

    def close(self):
        self.db = None
        self.closed = True


def make_app(monkeypatch, db):
    mongo = FakeMongo(db)
    monkeypatch.setattr("app.main.MongoDatabase", lambda uri: mongo)
    # Do not use a local .env or an external SMTP configuration in these tests.
    settings = Settings(_env_file=None, app_signing_secret="", brevo_smtp_user="",
                        brevo_smtp_pass="", brevo_sender_email="")
    return create_app(settings), mongo


def test_health_uptime_and_no_published_release(monkeypatch):
    db = FakeDatabase(releases=[{"version_code": 0, "is_published": False}])
    app, mongo = make_app(monkeypatch, db)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "uptime_seconds": response.json()["uptime_seconds"],
                                   "maintenance": False, "min_required_version": None}
        assert response.json()["uptime_seconds"] >= 0
        assert uuid.UUID(response.headers["X-Request-ID"]).version == 4
        calls = {entry[0]: entry for entry in db.calls}
        assert calls["app_releases"][1] == {"is_published": True}
        assert calls["app_releases"][3] == [("version_code", -1)]
    assert mongo.closed


def test_health_uses_latest_published_release_not_drafts(monkeypatch):
    db = FakeDatabase(maintenance=True, releases=[published(3, 2), published(5, 4),
                                                   {"version_code": 99, "is_published": False}])
    app, _ = make_app(monkeypatch, db)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "maintenance" and response.json()["maintenance"] is True
        assert response.json()["min_required_version"] == 4


@pytest.mark.parametrize("db", [
    FakeDatabase(settings={}),
    FakeDatabase(settings={"maintenance": 1}),
    FakeDatabase(releases=[{**published(), "min_required_version": True}]),
    FakeDatabase(releases=[{**published(), "expected_cert_sha256": None}]),
    FakeDatabase(releases=[{**published(), "github_release_apk_url":
                            "https://github.com/example/repo/releases/download/v5/app.apk?token=" + CANARY}]),
    FakeDatabase(releases=[{**published(), "github_release_apk_url":
                            "https://@github.com/example/repo/releases/download/v5/app.apk"}]),
    FakeDatabase(releases=[{**published(), "min_required_version": 6}]),
    FakeDatabase(failure=True),
])
def test_health_unavailable_does_not_expose_db_errors(monkeypatch, db):
    app, _ = make_app(monkeypatch, db)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "HEALTH_UNAVAILABLE"
        assert CANARY not in response.text


def test_missing_seed_settings_yields_service_unavailable(monkeypatch):
    db = FakeDatabase()
    db.settings = None
    app, _ = make_app(monkeypatch, db)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 503 and response.json()["error"]["code"] == "HEALTH_UNAVAILABLE"


def test_health_timeout_is_sanitized(monkeypatch):
    async def unavailable(db):
        raise TimeoutError(CANARY)
    monkeypatch.setattr("app.routes.health.read_health_data", unavailable)
    app, _ = make_app(monkeypatch, FakeDatabase())
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 503 and CANARY not in response.text


def test_formatter_discards_message_exception_and_arbitrary_fields():
    try:
        raise ValueError(CANARY)
    except ValueError:
        record = logging.LogRecord("firangi", logging.WARNING, __file__, 1, CANARY, (), __import__("sys").exc_info())
    record.event = "http_error"
    record.error_code = "HEALTH_UNAVAILABLE"
    record.status_code = 503
    record.request_id = str(uuid.uuid4())
    record.password = CANARY
    record.nested = {"otp": CANARY, "gemini_key": CANARY, "smtp_password": CANARY}
    data = json.loads(SafeJsonFormatter().format(record))
    assert data["event"] == "http_error" and data["error_code"] == "HEALTH_UNAVAILABLE"
    assert data["status_code"] == 503 and data["request_id"] == record.request_id
    assert CANARY not in json.dumps(data)
    record.event = {"untrusted": CANARY}
    assert json.loads(SafeJsonFormatter().format(record))["event"] == "other"


def test_structured_errors_preserve_safe_headers_and_hide_input(monkeypatch):
    app, _ = make_app(monkeypatch, FakeDatabase())
    class Payload(BaseModel):
        count: int

    @app.post("/test-validation")
    async def validation(payload: Payload):
        return {"ok": True}

    @app.get("/test-limited")
    async def limited():
        raise HTTPException(status_code=429, detail={"code": "RATE_LIMITED", "message": CANARY},
                            headers={"Retry-After": "15", "X-Secret": CANARY})

    @app.get("/test-crash")
    async def crash():
        raise RuntimeError(CANARY)

    logger = get_logger()
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(SafeJsonFormatter())
    logger.addHandler(handler)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            incoming_id = str(uuid.uuid4())
            invalid = client.post("/test-validation", json={"count": CANARY}, headers={"X-Request-ID": incoming_id})
            assert invalid.status_code == 422 and invalid.json()["error"]["code"] == "INVALID_REQUEST"
            assert invalid.headers["X-Request-ID"] != incoming_id and CANARY not in invalid.text
            limited_response = client.get("/test-limited")
            assert limited_response.status_code == 429 and limited_response.headers["Retry-After"] == "15"
            assert limited_response.json()["error"]["code"] == "RATE_LIMITED"
            assert "X-Secret" not in limited_response.headers and CANARY not in limited_response.text
            missing = client.get(f"/missing-{CANARY}?token={CANARY}")
            assert missing.status_code == 404 and missing.json()["error"]["code"] == "NOT_FOUND"
            method_error = client.get("/test-validation")
            assert method_error.status_code == 405 and method_error.headers["Allow"] == "POST"
            crash_response = client.get("/test-crash")
            assert crash_response.status_code == 500 and crash_response.json()["error"]["code"] == "INTERNAL_ERROR"
            assert CANARY not in crash_response.text
            for response in (invalid, limited_response, missing, crash_response):
                assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]
    finally:
        logger.removeHandler(handler)
        handler.close()
    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert {line["event"] for line in lines} == {"validation_error", "http_error", "unhandled_error"}
    assert CANARY not in stream.getvalue()


def test_failure_after_response_start_raises_sanitized_exception():
    async def downstream(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        raise RuntimeError(CANARY)
    async def exercise():
        middleware = SafeErrorMiddleware(downstream)
        scope = {"type": "http", "state": {}}
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}
        async def send(message):
            return None
        with pytest.raises(RuntimeError) as error:
            await middleware(scope, receive, send)
        assert "Response failed" in str(error.value)
        assert CANARY not in "".join(traceback.format_exception(error.value))
    run(exercise())


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_mongo_health_reads_published_version():
    async def exercise():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], serverSelectionTimeoutMS=3000, tz_aware=True)
        name = "firangi_phase10_test_" + uuid.uuid4().hex
        db = client[name]
        try:
            await client.admin.command("ping")
            await db.app_settings.insert_one({"_id": "global", "maintenance": False})
            await db.app_releases.insert_many([published(3, 2), published(5, 4),
                                               {"version_code": 99, "is_published": False}])
            assert await read_health_data(db) == (False, 4)
        finally:
            try:
                await client.drop_database(name)
            finally:
                client.close()
    run(exercise())


def test_all_api_responses_force_no_store_even_errors_and_conflicting_headers():
    from fastapi.responses import Response
    app = create_app(Settings(_env_file=None))

    @app.get("/cache-probe")
    async def cache_probe():
        response = Response("ok", headers={"Cache-Control": "public, max-age=3600", "Pragma": "cache"})
        response.raw_headers.append((b"Cache-Control", b"private, max-age=600"))
        return response

    @app.get("/error-probe")
    async def error_probe():
        raise RuntimeError(CANARY)

    client = TestClient(app, raise_server_exceptions=False)
    responses = [client.get("/cache-probe"), client.get("/error-probe"),
                 client.get("/not-a-route"), client.get("/owner/session"),
                 client.post("/auth/login", json={})]
    assert [item.status_code for item in responses] == [200, 500, 404, 401, 422]
    for response in responses:
        assert response.headers.get_list("cache-control") == ["no-store"]
        assert response.headers.get_list("pragma") == ["no-cache"]
        assert CANARY not in response.text


def test_health_read_failure_cancels_and_awaits_sibling_without_leaking():
    async def scenario():
        started, cancelled = asyncio.Event(), asyncio.Event()
        class Collection:
            def __init__(self, name): self.name = name
            async def find_one(self, *args, **kwargs):
                if self.name == "app_settings":
                    await started.wait()
                    raise ConnectionFailure(CANARY)
                started.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cancelled.set()
        class DB:
            def __getitem__(self, name): return Collection(name)
        with pytest.raises(ExceptionGroup):
            await asyncio.wait_for(read_health_data(DB()), timeout=1)
        assert cancelled.is_set()
    run(scenario())


def test_health_read_parent_cancellation_awaits_both_children():
    async def scenario():
        started = [asyncio.Event(), asyncio.Event()]
        stopped = [asyncio.Event(), asyncio.Event()]
        class Collection:
            def __init__(self, index): self.index = index
            async def find_one(self, *args, **kwargs):
                started[self.index].set()
                try:
                    await asyncio.Event().wait()
                finally:
                    stopped[self.index].set()
        class DB:
            def __getitem__(self, name): return Collection(0 if name == "app_settings" else 1)
        task = asyncio.create_task(read_health_data(DB()))
        await asyncio.wait_for(asyncio.gather(*(event.wait() for event in started)), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError): await task
        assert all(event.is_set() for event in stopped)
    run(scenario())


def test_health_route_sanitizes_concurrent_read_failure_and_cancels_sibling(monkeypatch):
    state = {"sibling_cancelled": False}
    class Collection:
        def __init__(self, name): self.name = name
        async def find_one(self, *args, **kwargs):
            if self.name == "app_settings":
                await asyncio.sleep(0.01)
                raise ConnectionFailure(CANARY)
            try:
                await asyncio.Event().wait()
            finally:
                state["sibling_cancelled"] = True
    class DB:
        def __getitem__(self, name): return Collection(name)
    app, _ = make_app(monkeypatch, DB())
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 503 and CANARY not in response.text
        assert response.json()["error"]["code"] == "HEALTH_UNAVAILABLE"
        assert response.headers["cache-control"] == "no-store"
    assert state["sibling_cancelled"]


def test_health_reads_accept_motor_style_futures():
    async def scenario():
        class Collection:
            def __init__(self, name): self.name = name
            def find_one(self, *args, **kwargs):
                future = asyncio.get_running_loop().create_future()
                future.set_result({"maintenance": False} if self.name == "app_settings" else None)
                return future
        class DB:
            def __getitem__(self, name): return Collection(name)
        assert await read_health_data(DB()) == (False, None)
    run(scenario())


def test_health_failure_cancels_motor_style_future_sibling():
    async def scenario():
        futures = []
        class Collection:
            def __init__(self, name): self.name = name
            def find_one(self, *args, **kwargs):
                future = asyncio.get_running_loop().create_future()
                futures.append(future)
                if self.name == "app_settings":
                    asyncio.get_running_loop().call_soon(future.set_exception, ConnectionFailure(CANARY))
                return future
        class DB:
            def __getitem__(self, name): return Collection(name)
        with pytest.raises(ExceptionGroup):
            await read_health_data(DB())
        assert len(futures) == 2 and futures[1].cancelled()
    run(scenario())
