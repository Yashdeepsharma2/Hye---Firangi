"""Atomic current-session logout tests; optional live replica-set integration."""
import asyncio
import copy
import os
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from bson import Int64
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern

from app.config import Settings
from app.core.active_session import ActiveSessionGuard, SessionRevoked
from app.core.security import InvalidAccessToken, verify_access_token
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.user import User
from app.services.login import LoginService
from app.services.logout import LogoutService, LogoutUnavailable
from app.services.session_transfer import SessionTransferService
from test_active_session import GuardDB, token_for
from test_login import EMAIL, PASSWORD, SECRET, FakeDB as LoginDB
from test_session_transfer import CODE, active_db, snapshot
from test_signup_verification import FakeQueue, run


def _bson_type(value):
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, Int64):
        return "long"
    if isinstance(value, int):
        return "int"
    if isinstance(value, str):
        return "string"
    if isinstance(value, datetime):
        return "date"
    if isinstance(value, list):
        return "array"
    return "null"


def _expr(doc, item, *, now):
    if isinstance(item, str):
        return now if item == "$$NOW" else doc.get(item[1:]) if item.startswith("$") else item
    if isinstance(item, list):
        return [_expr(doc, x, now=now) for x in item]
    if not isinstance(item, dict):
        return item
    if "$and" in item:
        return all(_expr(doc, x, now=now) for x in item["$and"])
    if "$subtract" in item:
        a, b = (_expr(doc, x, now=now) for x in item["$subtract"])
        return a - timedelta(milliseconds=b)
    if "$type" in item:
        return _bson_type(_expr(doc, item["$type"], now=now))
    if "$in" in item:
        a, b = (_expr(doc, x, now=now) for x in item["$in"])
        return a in b
    if "$eq" in item or "$gt" in item:
        op = "$eq" if "$eq" in item else "$gt"
        a, b = (_expr(doc, x, now=now) for x in item[op])
        if op == "$eq":
            return a == b
        return a is not None and b is not None and type(a) is type(b) and a > b
    raise AssertionError("unexpected expression")


def _matches(doc, query, *, now):
    for key, value in query.items():
        if key == "$expr":
            if not _expr(doc, value, now=now):
                return False
        else:
            current = doc.get(key)
            # Mongo scalar equality can match an array element; $expr must guard types.
            if isinstance(current, list) and not isinstance(value, list):
                if value not in current:
                    return False
            elif current != value:
                return False
    return True


class LogoutUsers:
    def __init__(self, db):
        self.db, self.options, self.calls = db, None, []
        self.fail = self.unknown = self.unacknowledged = self.bad_result = False
        self.before = None
        self.server_time = None
    def with_options(self, **kwargs):
        self.options = kwargs
        return self
    async def update_one(self, query, update, *, collation):
        assert collation.document == {"locale": "simple"}
        self.calls.append(copy.deepcopy(query))
        async with self.db.lock:
            if self.before:
                self.before(self.db.docs["users"])
                self.before = None
            if self.fail:
                raise RuntimeError("private database credential")
            if self.unacknowledged:
                return SimpleNamespace(acknowledged=False)
            if self.bad_result:
                return SimpleNamespace(acknowledged=True, matched_count=1, modified_count=0)
            for doc in self.db.docs["users"]:
                if _matches(doc, query, now=self.server_time or datetime.now(timezone.utc)):
                    doc.update(update["$set"])
                    doc["session_version"] += update["$inc"]["session_version"]
                    if self.unknown:
                        raise RuntimeError("unknown write outcome")
                    return SimpleNamespace(acknowledged=True, matched_count=1, modified_count=1)
            return SimpleNamespace(acknowledged=True, matched_count=0, modified_count=0)


class LogoutDB:
    def __init__(self, db):
        self.users = LogoutUsers(db)
    def __getitem__(self, name):
        assert name == "users"
        return self.users


def active_guard(db):
    return ActiveSessionGuard(GuardDB(lambda: db.docs["users"]), secret=SecretStr(SECRET))


def test_logout_clears_only_current_session_and_old_token_is_revoked():
    async def scenario():
        db = active_db()
        original = copy.deepcopy(db.docs["users"][0])
        token = token_for(original)
        guard = active_guard(db)
        principal = await guard.validate(token)
        logout_db = LogoutDB(db)
        await LogoutService(logout_db).logout(principal)
        user = db.docs["users"][0]
        assert user["session_version"] == original["session_version"] + 1
        for field in ("active_session_id", "session_expires_at", "session_started_at", "session_phone_label"):
            assert user[field] is None
        assert user["email_verified"] is True and user["password_hash"] == original["password_hash"]
        assert logout_db.users.options["write_concern"].document == {"w": "majority"}
        query = logout_db.users.calls[0]
        assert query["_id"] == original["_id"] and query["session_version"] == original["session_version"]
        assert "$$NOW" in repr(query) and "bound_session_id" not in query
        assert verify_access_token(token, secret=SECRET)["session_version"] == original["session_version"]
        with pytest.raises(SessionRevoked):
            await guard.validate(token)
        # Login after logout can create a fresh version, not reuse the old token.
        login = LoginService(LoginDB([user]), secret=SecretStr(SECRET))
        new = await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
        assert verify_access_token(new, secret=SECRET)["session_version"] == original["session_version"] + 2
        await login.close()
    run(scenario())


@pytest.mark.parametrize("change", ["session", "version", "banned", "unverified", "expired", "email"])
def test_inflight_session_change_prevents_logout(change):
    async def scenario():
        db = active_db()
        token = token_for(db.docs["users"][0])
        principal = await active_guard(db).validate(token)
        user = db.docs["users"][0]
        if change == "session":
            user.update(active_session_id=str(uuid.uuid4()), session_version=4)
        elif change == "version":
            user["session_version"] += 1
        elif change == "banned":
            user["is_banned"] = True
        elif change == "unverified":
            user["email_verified"] = False
        elif change == "expired":
            user["session_expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        else:
            user["email"] = "other@example.com"
        before = copy.deepcopy(user)
        with pytest.raises(SessionRevoked):
            await LogoutService(LogoutDB(db)).logout(principal)
        assert user == before
    run(scenario())


@pytest.mark.parametrize("field", ["email_verified", "is_banned", "active_session_id", "session_version", "session_expires_at"])
def test_array_or_bool_mongo_equality_cannot_bypass_scalar_predicates(field):
    async def scenario():
        db = active_db()
        user = db.docs["users"][0]
        principal = await active_guard(db).validate(token_for(user))
        user[field] = [user[field]]
        before = copy.deepcopy(user)
        with pytest.raises(SessionRevoked):
            await LogoutService(LogoutDB(db)).logout(principal)
        assert user == before
    run(scenario())


def test_token_expiry_is_rechecked_before_write_and_in_server_predicate():
    async def scenario():
        db = active_db()
        principal = await active_guard(db).validate(token_for(db.docs["users"][0]))
        service_db = LogoutDB(db)
        with pytest.raises(InvalidAccessToken):
            await LogoutService(service_db).logout(replace(principal, token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        assert not service_db.users.calls
        service_db.users.server_time = principal.token_expires_at + timedelta(seconds=1)
        with pytest.raises(SessionRevoked):
            await LogoutService(service_db).logout(principal)
        assert db.docs["users"][0]["active_session_id"] is not None
    run(scenario())


def test_invalid_principal_and_version_overflow_fail_closed():
    async def scenario():
        db = active_db()
        principal = await active_guard(db).validate(token_for(db.docs["users"][0]))
        service_db = LogoutDB(db)
        for invalid in (None, replace(principal, session_version=2**63 - 1), replace(principal, session_version=True),
                        replace(principal, token_expires_at=datetime.now())):
            with pytest.raises(LogoutUnavailable):
                await LogoutService(service_db).logout(invalid)
        assert not service_db.users.calls
    run(scenario())


@pytest.mark.parametrize("failure", ["fail", "unknown", "unacknowledged", "bad_result"])
def test_database_failure_is_sanitized_and_unknown_write_may_have_committed(failure):
    async def scenario():
        db = active_db()
        token = token_for(db.docs["users"][0])
        guard = active_guard(db)
        principal = await guard.validate(token)
        target = LogoutDB(db)
        setattr(target.users, failure, True)
        with pytest.raises(LogoutUnavailable) as error:
            await LogoutService(target).logout(principal)
        assert "private" not in str(error.value) and "unknown" not in str(error.value)
        assert (db.docs["users"][0]["active_session_id"] is None) == (failure == "unknown")
        if failure == "unknown":
            with pytest.raises(SessionRevoked):
                await guard.validate(token)
    run(scenario())


def test_hanging_write_fails_closed_without_blind_retry(monkeypatch):
    import app.services.logout as module
    monkeypatch.setattr(module, "_WRITE_TIMEOUT_SECONDS", 0.01)
    async def scenario():
        db = active_db()
        principal = await active_guard(db).validate(token_for(db.docs["users"][0]))
        target = LogoutDB(db)
        count, cancelled = [], asyncio.Event()
        async def hanging(*args, **kwargs):
            count.append(1)
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        target.users.update_one = hanging
        with pytest.raises(LogoutUnavailable):
            await LogoutService(target).logout(principal)
        assert count == [1] and cancelled.is_set()
    run(scenario())


def test_cancelled_logout_after_write_does_not_claim_success(monkeypatch):
    async def scenario():
        db = active_db()
        principal = await active_guard(db).validate(token_for(db.docs["users"][0]))
        target = LogoutDB(db)
        original = target.users.update_one
        written = asyncio.Event()
        async def delay_response(*args, **kwargs):
            result = await original(*args, **kwargs)
            written.set()
            await asyncio.Event().wait()
            return result
        target.users.update_one = delay_response
        task = asyncio.create_task(LogoutService(target).logout(principal))
        await asyncio.wait_for(written.wait(), 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert db.docs["users"][0]["active_session_id"] is None
    run(scenario())


def test_logout_revokes_pending_transfer_and_stale_logout_cannot_clear_new_session(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        old = snapshot(db)
        guard = active_guard(db)
        principal = await guard.validate(token_for(db.docs["users"][0]))
        transfer = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await transfer.start(old)
        await LogoutService(LogoutDB(db)).logout(principal)
        assert await transfer.confirm(old, otp=CODE, phone_label="My phone") is None
        assert db.docs["users"][0]["active_session_id"] is None
        # A different run where transfer wins before the stale logout.
        db, queue = active_db(), FakeQueue()
        old = snapshot(db)
        guard = active_guard(db)
        principal = await guard.validate(token_for(db.docs["users"][0]))
        transfer = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await transfer.start(old)
        new_token = await transfer.confirm(snapshot(db), otp=CODE, phone_label="Android phone")
        before = copy.deepcopy(db.docs["users"][0])
        with pytest.raises(SessionRevoked):
            await LogoutService(LogoutDB(db)).logout(principal)
        assert db.docs["users"][0] == before
        assert (await guard.validate(new_token)).session_version == 4
    run(scenario())


@pytest.mark.parametrize("order", ["logout_first", "transfer_first"])
def test_concurrent_logout_and_transfer_have_one_consistent_winner(order, monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        db, queue = active_db(), FakeQueue()
        old = snapshot(db)
        guard = active_guard(db)
        principal = await guard.validate(token_for(db.docs["users"][0]))
        transfer = SessionTransferService(db, queue, secret=SecretStr(SECRET))
        await transfer.start(old)
        logout = LogoutService(LogoutDB(db))
        calls = (logout.logout(principal), transfer.confirm(snapshot(db), otp=CODE, phone_label="My phone"))
        if order == "transfer_first":
            calls = calls[::-1]
        outcomes = await asyncio.gather(*calls, return_exceptions=True)
        logout_result, transfer_result = outcomes if order == "logout_first" else outcomes[::-1]
        if logout_result is None:
            assert transfer_result is None and db.docs["users"][0]["active_session_id"] is None
        else:
            assert isinstance(logout_result, SessionRevoked) and isinstance(transfer_result, str)
            assert (await guard.validate(transfer_result)).session_version == 4
        assert db.docs["users"][0]["session_version"] == 4
    run(scenario())


def test_http_logout_requires_guard_and_never_exposes_session_data(capsys):
    db = active_db()
    token = token_for(db.docs["users"][0])
    old_id = db.docs["users"][0]["active_session_id"]
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard, app.state.logout_service = active_guard(db), LogoutService(LogoutDB(db))
    client = TestClient(app, client=("127.0.0.1", 1234))
    assert client.post("/auth/logout").status_code == 401
    result = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 204 and result.content == b"" and result.headers["cache-control"] == "no-store"
    repeat = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert repeat.status_code == 401 and repeat.json()["error"]["code"] == "SESSION_REVOKED"
    assert client.get("/auth/session", headers={"Authorization": "Bearer " + token}).status_code == 401
    assert token not in repeat.text and EMAIL not in repeat.text and old_id not in repeat.text
    logs = capsys.readouterr().err
    assert token not in logs and EMAIL not in logs and old_id not in logs
    assert app.openapi()["paths"]["/auth/logout"]["post"]["security"] == [{"HTTPBearer": []}]


def test_http_unknown_write_reports_503_then_old_token_rejected():
    db = active_db()
    token = token_for(db.docs["users"][0])
    target = LogoutDB(db)
    target.users.unknown = True
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard, app.state.logout_service = active_guard(db), LogoutService(target)
    client = TestClient(app, client=("127.0.0.1", 1234))
    result = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 503 and result.json()["error"]["code"] == "LOGOUT_UNAVAILABLE"
    assert "unknown" not in result.text and "private" not in result.text
    retry = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert retry.status_code == 401 and retry.json()["error"]["code"] == "SESSION_REVOKED"


def test_lifecycle_registers_logout_even_without_mail(monkeypatch):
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
        assert isinstance(app.state.logout_service, LogoutService)
    assert app.state.logout_service is None


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="MONGO_REPLICA_TEST_URI is not configured")
def test_live_replica_logout_and_concurrent_transfer(monkeypatch):
    monkeypatch.setattr("app.services.session_transfer.generate_otp", lambda: CODE)
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_logout_test_" + uuid.uuid4().hex
        db = client[name]
        login = None
        try:
            await create_indexes(db)
            original = active_db().docs["users"][0]
            await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(original)
            guard = ActiveSessionGuard(db, secret=SecretStr(SECRET))
            token = token_for(original)
            principal = await guard.validate(token)
            await LogoutService(db).logout(principal)
            with pytest.raises(SessionRevoked):
                await guard.validate(token)
            login = LoginService(db, secret=SecretStr(SECRET))
            new = await login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            assert (await guard.validate(new)).session_version == 5
            await db.users.with_options(write_concern=WriteConcern("majority")).delete_many({})
            await db.email_otps.with_options(write_concern=WriteConcern("majority")).delete_many({})
            original = active_db().docs["users"][0]
            await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(original)
            token = token_for(original)
            principal = await guard.validate(token)
            transfer = SessionTransferService(db, FakeQueue(), secret=SecretStr(SECRET))
            await transfer.start(User.model_validate(original))
            user = User.model_validate(await db.users.find_one({"_id": original["_id"]}))
            logout_result, transfer_result = await asyncio.gather(
                LogoutService(db).logout(principal), transfer.confirm(user, otp=CODE, phone_label="My phone"),
                return_exceptions=True)
            current = await db.users.find_one({"_id": original["_id"]})
            assert current["session_version"] == 4
            if logout_result is None:
                assert transfer_result is None and current["active_session_id"] is None
            else:
                assert isinstance(logout_result, SessionRevoked) and isinstance(transfer_result, str)
                assert (await guard.validate(transfer_result)).session_version == 4
            with pytest.raises(SessionRevoked):
                await guard.validate(token)
        finally:
            if login is not None:
                await login.close()
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_http_stale_logout_cannot_clear_a_new_session():
    db = active_db()
    token = token_for(db.docs["users"][0])
    target = LogoutDB(db)
    replacement_id = str(uuid.uuid4())
    def replace_during_write(records):
        records[0].update(active_session_id=replacement_id, session_version=4)
    target.users.before = replace_during_write
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard, app.state.logout_service = active_guard(db), LogoutService(target)
    client = TestClient(app, client=("127.0.0.1", 1234))
    result = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 401 and result.json()["error"]["code"] == "SESSION_REVOKED"
    assert db.docs["users"][0]["active_session_id"] == replacement_id and db.docs["users"][0]["session_version"] == 4


def test_http_logout_service_absence_and_write_failure_fail_closed():
    db = active_db()
    token = token_for(db.docs["users"][0])
    app = create_app(Settings(_env_file=None))
    app.state.active_session_guard, app.state.logout_service = active_guard(db), None
    client = TestClient(app, client=("127.0.0.1", 1234))
    result = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 503 and result.json()["error"]["code"] == "LOGOUT_UNAVAILABLE"
    target = LogoutDB(db)
    target.users.fail = True
    app.state.logout_service = LogoutService(target)
    result = client.post("/auth/logout", headers={"Authorization": "Bearer " + token})
    assert result.status_code == 503 and "private" not in result.text
    assert db.docs["users"][0]["active_session_id"] is not None
