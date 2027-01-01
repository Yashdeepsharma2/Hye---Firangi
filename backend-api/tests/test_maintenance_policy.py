"""Synthetic middleware checks and opt-in disposable replica verification."""
import asyncio
import os
import uuid
from types import SimpleNamespace

import pytest
import httpx
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReadPreference
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.config import Settings
from app.core.maintenance import EXEMPT_HTTP_ROUTES, read_maintenance
from app.main import create_app

CANARY = "private-maintenance-db-error-do-not-disclose"


class FakeCollection:
    def __init__(self, value):
        self.value = value
        self.options = None
        self.calls = []

    def with_options(self, **kwargs):
        self.options = kwargs
        return self

    async def find_one(self, query, projection, **kwargs):
        self.calls.append((query, projection, kwargs))
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


class FakeDatabase:
    def __init__(self, value):
        self.collection = FakeCollection(value)

    def __getitem__(self, name):
        assert name == "app_settings"
        return self.collection


def production_app(db):
    # Synthetic copy tests create_app branch; it is not production config validation.
    settings = Settings(_env_file=None, app_env="development").model_copy(update={"app_env": "production"})
    app = create_app(settings)
    app.state.mongo = SimpleNamespace(db=db)
    return app


def test_active_and_maintenance_transitions_and_primary_majority_read():
    db = FakeDatabase({"maintenance": False})
    client = TestClient(production_app(db))
    response = client.get("/")
    assert response.status_code == 200
    assert db.collection.options == {"read_preference": ReadPreference.PRIMARY, "read_concern": ReadConcern("majority")}
    assert db.collection.calls == [({"_id": "global"}, {"_id": 0, "maintenance": 1}, {"max_time_ms": 1500})]
    db.collection.value = {"maintenance": True}
    response = client.get("/")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
    uuid.UUID(response.headers["x-request-id"])
    db.collection.value = {"maintenance": False}
    assert client.get("/").status_code == 200


@pytest.mark.parametrize("bad", [None, {}, {"maintenance": None}, {"maintenance": 0},
                                  {"maintenance": "false"}, RuntimeError(CANARY)])
def test_missing_invalid_or_failed_read_denies_without_sensitive_details(bad):
    client = TestClient(production_app(FakeDatabase(bad)))
    response = client.post("/auth/login", json={"password": CANARY})
    assert response.status_code == 503
    assert CANARY not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_timeout_fails_closed_and_cancellation_is_propagated(monkeypatch):
    monkeypatch.setattr("app.core.maintenance.READ_TIMEOUT_SECONDS", 0.01)
    db = FakeDatabase({"maintenance": False})
    async def slow_read(*args, **kwargs):
        await asyncio.sleep(1)
    db.collection.find_one = slow_read
    response = TestClient(production_app(db)).get("/")
    assert response.status_code == 503

    async def cancelled(*args, **kwargs):
        raise asyncio.CancelledError()
    db.collection.find_one = cancelled
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(read_maintenance(db))


def test_only_exact_health_and_authenticated_logout_routes_bypass_gate():
    assert EXEMPT_HTTP_ROUTES == {("GET", "/health"), ("POST", "/auth/logout"), ("POST", "/owner/logout")}
    client = TestClient(production_app(FakeDatabase(RuntimeError(CANARY))))
    assert client.post("/auth/logout").status_code == 401
    assert client.post("/owner/logout").status_code == 401
    # Health reaches its own handler (missing runtime state -> handled 503).
    health = client.get("/health")
    assert health.status_code == 503
    assert health.json()["error"]["code"] == "HEALTH_UNAVAILABLE"
    for method, path in (("GET", "/auth/logout"), ("POST", "/health"),
                         ("POST", "/auth/logout/extra"), ("POST", "/owner/logout/extra")):
        assert client.request(method, path).status_code == 503


def test_no_database_is_unavailable_and_development_is_not_enforced():
    app = production_app(None)
    assert TestClient(app).get("/").status_code == 503
    development = create_app(Settings(_env_file=None, app_env="development"))
    assert TestClient(development).get("/").status_code == 200


def test_maintenance_rejects_before_reading_http_body():
    async def scenario():
        app = production_app(FakeDatabase({"maintenance": True}))
        consumed = []
        async def forbidden_body():
            consumed.append(True)
            yield b"synthetic-private-body"
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/auth/login", content=forbidden_body())
            assert response.status_code == 503
            assert "synthetic-private-body" not in response.text
            assert consumed == []
    asyncio.run(scenario())


def test_maintenance_does_not_cancel_already_admitted_requests():
    async def scenario():
        db = FakeDatabase({"maintenance": False})
        app = production_app(db)
        entered, release = asyncio.Event(), asyncio.Event()

        @app.get("/test-in-flight")
        async def admitted():
            entered.set()
            await release.wait()
            return {"ok": True}

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            task = asyncio.create_task(client.get("/test-in-flight"))
            await asyncio.wait_for(entered.wait(), timeout=1)
            db.collection.value = {"maintenance": True}
            assert (await client.get("/test-in-flight")).status_code == 503
            release.set()
            assert (await asyncio.wait_for(task, timeout=1)).status_code == 200
    asyncio.run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
def test_disposable_replica_maintenance_transitions():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], serverSelectionTimeoutMS=5000)
        db = client["firangi_maintenance_test_" + uuid.uuid4().hex]
        try:
            settings = db["app_settings"].with_options(write_concern=WriteConcern("majority"))
            with pytest.raises(ValueError):
                await read_maintenance(db)
            await settings.insert_one({"_id": "global", "maintenance": False})
            assert await read_maintenance(db) is False
            app = production_app(db)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
                assert (await http.get("/")).status_code == 200
                await settings.update_one({"_id": "global"}, {"$set": {"maintenance": True}})
                assert await read_maintenance(db) is True
                assert (await http.get("/")).status_code == 503
                assert (await http.post("/auth/logout")).status_code == 401
                await settings.update_one({"_id": "global"}, {"$set": {"maintenance": [False]}})
                with pytest.raises(ValueError):
                    await read_maintenance(db)
                assert (await http.get("/")).status_code == 503
                await settings.update_one({"_id": "global"}, {"$set": {"maintenance": False}})
                assert (await http.get("/")).status_code == 200
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    asyncio.run(scenario())
