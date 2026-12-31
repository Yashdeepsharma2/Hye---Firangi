"""Read-only catalog safety checks using fakes; disposable Mongo checks are separate."""
import asyncio
import copy
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.active_session import require_active_session, SessionRevoked
from app.core.security import InvalidAccessToken
from app.db.seed import PLAN_DEFAULTS
from app.main import create_app
from app.models.plan import Plan
from app.services.plan_catalog import CatalogUnavailable, PlanCatalog
from test_active_session import active_record
from test_session_transfer import FakeLimiter
from test_user_profile import principal


def run(coro): return asyncio.run(coro)


def example(index=0):
    data = dict(PLAN_DEFAULTS[index])
    data["is_active"] = True
    return Plan(**data).to_mongo()


class Cursor:
    def __init__(self, collection): self.collection = collection
    def sort(self, key, direction):
        self.collection.sort_key = key, direction
        return self
    def limit(self, value):
        self.collection.limit_value = value
        return self
    async def to_list(self, *, length):
        assert length == 51
        if self.collection.block: await asyncio.Event().wait()
        if self.collection.error: raise self.collection.error
        return copy.deepcopy(self.collection.records)


class DB:
    def __init__(self, records):
        self.records, self.block, self.error = records, False, None
        self.options = None
        self.query = None
    def __getitem__(self, key): assert key == "plans"; return self
    def with_options(self, **kwargs): self.options = kwargs; return self
    def find(self, query, *, max_time_ms):
        assert max_time_ms == 2000
        self.query = query
        return Cursor(self)


def test_catalog_returns_allowlisted_fields_using_bounded_majority_read():
    async def scenario():
        user = principal(active_record())
        db = DB([example()])
        result = await PlanCatalog(db).list_public(user)
        assert result == [{"plan_id": "starter", "name": "Firangi Starter", "price_inr": 20, "billing_interval": "month"}]
        assert db.options["read_preference"].name == "Primary" and db.options["read_concern"].level == "majority"
        assert db.limit_value == 51 and db.sort_key == ("plan_id", 1)
        assert db.query["is_public"] is True and db.query["is_owner_only"] is False
        assert "$type" in str(db.query)
        assert "monthly_quotas" not in repr(result) and "_id" not in result[0]
    run(scenario())


@pytest.mark.parametrize("field,value", [
    ("is_active", False), ("is_public", False), ("is_owner_only", True), ("unlimited", True),
    ("display_name", "Bad\nlabel"), ("display_name", "bad\u202ename"), ("display_name", "padded "),
    ("price_inr", True), ("price_inr", 1_000_000_001), ("monthly_quotas", {}), ("plan_id", "owner"), ("plan_id", "OWNER"),
])
def test_invalid_public_record_fails_closed(field, value):
    async def scenario():
        data = example(); data[field] = value
        with pytest.raises(CatalogUnavailable): await PlanCatalog(DB([data])).list_public(principal(active_record()))
    run(scenario())


def test_catalog_rejects_duplicate_or_excessive_records_and_database_errors():
    async def scenario():
        user = principal(active_record())
        for records in ([example()] * 2, [example()] * 51):
            with pytest.raises(CatalogUnavailable): await PlanCatalog(DB(records)).list_public(user)
        db = DB([]); db.error = RuntimeError("private connection and catalog details")
        with pytest.raises(CatalogUnavailable) as failure: await PlanCatalog(db).list_public(user)
        assert "private" not in str(failure.value)
        db.error = None; db.block = True
        with pytest.raises(CatalogUnavailable): await PlanCatalog(db, timeout_seconds=0.01).list_public(user)
    run(scenario())


def test_session_expiry_checked_before_and_after_read():
    async def scenario():
        user = principal(active_record()); db = DB([example()])
        with pytest.raises(InvalidAccessToken):
            await PlanCatalog(db).list_public(replace(user, token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        with pytest.raises(SessionRevoked):
            await PlanCatalog(db).list_public(replace(user, session_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        user = replace(user, token_expires_at=datetime.now(timezone.utc) + timedelta(milliseconds=100))
        old = Cursor.to_list
        async def slow(cursor, **kwargs):
            await asyncio.sleep(.15)
            return await old(cursor, **kwargs)
        Cursor.to_list = slow
        try:
            with pytest.raises(InvalidAccessToken): await PlanCatalog(db).list_public(user)
        finally:
            Cursor.to_list = old
    run(scenario())


def test_route_requires_auth_rate_limit_opt_in_and_no_purchase_claim():
    settings = Settings(_env_file=None, plan_catalog_enabled=False)
    app = create_app(settings)
    client = TestClient(app, client=("127.0.0.1", 1234))
    assert client.get("/plans").status_code == 401
    user = principal(active_record())
    app.dependency_overrides[require_active_session] = lambda: user
    limiter = FakeLimiter(); app.state.rate_limiter = limiter
    db = DB([example()]); app.state.plan_catalog = PlanCatalog(db)
    assert client.get("/plans").status_code == 503 and db.query is None
    app.state.plan_catalog_enabled = True
    response = client.get("/plans")
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert response.json() == {"plans": [{"plan_id": "starter", "name": "Firangi Starter", "price_inr": 20,
                                         "billing_interval": "month"}], "purchase_available": False, "quota_enforced": False}
    assert limiter.calls == ["catalog", "catalog"] and user.email not in response.text
    limiter.deny = "catalog"
    assert client.get("/plans").status_code == 429
    app.state.rate_limiter = None
    assert client.get("/plans").status_code == 503
