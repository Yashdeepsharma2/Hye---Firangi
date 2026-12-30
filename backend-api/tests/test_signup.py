"""Signup initiation tests; delivery and database integration are opt-in."""
import asyncio
import os
import threading
import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError
from pymongo.errors import DuplicateKeyError

from app.config import Settings
from app.core.rate_limiter import Decision
from app.core.security import verify_password, verify_verification_value
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.auth import SignupRequest
from app.services.signup import PasswordHashPool, SignupService, SignupUnavailable

SECRET = "s" * 40
BODY = dict(name=" Asha ", age=25, mobile="+919876543210", email="ASHA@EXAMPLE.COM", password="a good long password", language_pref="hi-IN")


class Collection:
    def __init__(self, name):
        self.name, self.docs, self.fail = name, {}, False

    async def insert_one(self, doc):
        if self.fail:
            raise RuntimeError("private database failure")
        if self.name == "users" and any(d["email"] == doc["email"] for d in self.docs.values()):
            raise DuplicateKeyError("duplicate")
        self.docs[doc["_id"]] = doc

    async def delete_one(self, query):
        doc = self.docs.get(query["_id"])
        if doc and all(doc.get(k) == v for k, v in query.items()):
            del self.docs[query["_id"]]


class DB:
    def __init__(self):
        self.collections = {name: Collection(name) for name in ("users", "email_otps")}

    def __getitem__(self, name):
        return self.collections[name]


class Queue:
    def __init__(self, fail=False):
        self.jobs, self.fail = [], fail

    def submit(self, **kwargs):
        if self.fail:
            raise RuntimeError("private smtp error")
        self.jobs.append(kwargs)


def run(coro):
    return asyncio.run(coro)


def test_signup_storage_and_duplicate_are_safe():
    async def scenario():
        db, queue = DB(), Queue()
        service = SignupService(db, queue, secret=SecretStr(SECRET))
        data = SignupRequest(**BODY)
        await service.signup(data)
        user = next(iter(db["users"].docs.values()))
        otp = next(iter(db["email_otps"].docs.values()))
        job = queue.jobs[0]
        assert user["email"] == "asha@example.com" and not user["email_verified"]
        assert user["unverified_expires_at"] - user["created_at"] == timedelta(hours=24)
        assert verify_password(BODY["password"], user["password_hash"])
        assert BODY["password"] not in repr(user)
        assert otp["user_id"] == str(user["_id"]) and otp["expires_at"] - otp["created_at"] == timedelta(minutes=10)
        assert job["expires_at"] == otp["expires_at"] and job["template"] == "signup_otp"
        code = job["values"]["otp"]
        assert len(code) == 6 and code not in repr(otp)
        assert verify_verification_value(code, otp["otp_hash"], secret=SECRET, purpose="signup", subject=user["email"])
        await service.signup(SignupRequest(**{**BODY, "name": "Other", "password": "different password"}))
        assert list(db["users"].docs.values()) == [user] and len(queue.jobs) == 1 and len(db["email_otps"].docs) == 1
        await service.close()
    run(scenario())


@pytest.mark.parametrize("failure", ["user", "otp", "queue"])
def test_failure_compensation_and_sanitized_errors(failure):
    async def scenario():
        db, queue = DB(), Queue(fail=failure == "queue")
        if failure in ("user", "otp"):
            db["users" if failure == "user" else "email_otps"].fail = True
        service = SignupService(db, queue, secret=SecretStr(SECRET))
        with pytest.raises(SignupUnavailable) as error:
            await service.signup(SignupRequest(**BODY))
        assert "private" not in str(error.value)
        assert not db["users"].docs and not db["email_otps"].docs and not queue.jobs
        await service.close()
    run(scenario())


@pytest.mark.parametrize("field,value", [("name", "A\nB"), ("age", True), ("mobile", "abc"), ("email", "not-email"),
                                         ("password", "short"), ("language_pref", "bad language"), ("is_banned", True)])
def test_request_validation(field, value):
    with pytest.raises(ValidationError):
        SignupRequest(**{**BODY, field: value})


def test_password_pool_limits_and_cancellation(monkeypatch):
    started, release = threading.Event(), threading.Event()
    def fake_hash(_):
        started.set()
        release.wait(3)
        return "hashed"
    monkeypatch.setattr("app.services.signup.hash_password", fake_hash)
    async def scenario():
        pool = PasswordHashPool(1)
        first = asyncio.create_task(pool.hash("password"))
        assert await asyncio.to_thread(started.wait, 2)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        with pytest.raises(SignupUnavailable):
            await pool.hash("other")
        release.set()
        await pool.close()
    run(scenario())


class Limiter:
    def __init__(self, allowed=True):
        self.allowed, self.calls = allowed, []
    async def check(self, action, *, ip, email):
        self.calls.append((action, email))
        return Decision(self.allowed, 7)


class RouteService:
    def __init__(self, failure=False):
        self.calls, self.failure = [], failure
    async def signup(self, data):
        self.calls.append(data)
        if self.failure:
            raise SignupUnavailable("private")


def test_route_rate_limit_validation_and_safe_responses():
    app = create_app(Settings(_env_file=None))
    service, limiter = RouteService(), Limiter()
    app.state.signup_service, app.state.rate_limiter = service, limiter
    client = TestClient(app, client=("127.0.0.1", 5555))
    response = client.post("/auth/signup", json=BODY)
    assert response.status_code == 202 and response.json() == {"message": "If eligible, a verification code may be sent."}
    assert limiter.calls == [("otp_send", "asha@example.com")] and len(service.calls) == 1
    limiter.allowed = False
    response = client.post("/auth/signup", json=BODY)
    assert response.status_code == 429 and response.headers["Retry-After"] == "7" and len(service.calls) == 1
    response = client.post("/auth/signup", json={**BODY, "password": "short"})
    assert response.status_code == 422 and BODY["email"] not in response.text
    limiter.allowed = True
    service.failure = True
    response = client.post("/auth/signup", json=BODY)
    assert response.status_code == 503 and "private" not in response.text
    app.state.signup_service = None
    assert client.post("/auth/signup", json=BODY).status_code == 503
    app.state.rate_limiter = None
    assert client.post("/auth/signup", json=BODY).status_code == 503


@pytest.mark.skipif(not os.getenv("MONGO_TEST_URI"), reason="MONGO_TEST_URI is not configured")
def test_live_signup_unique_and_indexes():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)
        name = "firangi_signup_test_" + uuid.uuid4().hex
        db, queue = client[name], Queue()
        try:
            await create_indexes(db)
            service = SignupService(db, queue, secret=SecretStr(SECRET))
            await asyncio.gather(*(service.signup(SignupRequest(**BODY)) for _ in range(2)))
            assert await db.users.count_documents({}) == 1 and await db.email_otps.count_documents({}) == 1
            assert len(queue.jobs) == 1
            indexes = await db.users.index_information()
            assert indexes["users_unverified_ttl"]["partialFilterExpression"] == {"email_verified": False}
            await service.close()
        finally:
            await client.drop_database(name)
            client.close()
    run(scenario())


def test_concurrent_signup_only_one_mail():
    async def scenario():
        db, queue = DB(), Queue()
        service = SignupService(db, queue, secret=SecretStr(SECRET))
        await asyncio.gather(*(service.signup(SignupRequest(**BODY)) for _ in range(2)))
        assert len(db["users"].docs) == len(db["email_otps"].docs) == len(queue.jobs) == 1
        await service.close()
    run(scenario())


def test_cancellation_during_otp_write_cleans_up():
    async def scenario():
        db, queue = DB(), Queue()
        waiting = asyncio.Event()
        original = db["email_otps"].insert_one
        async def delayed(doc):
            await original(doc)
            waiting.set()
            await asyncio.Event().wait()
        db["email_otps"].insert_one = delayed
        service = SignupService(db, queue, secret=SecretStr(SECRET))
        task = asyncio.create_task(service.signup(SignupRequest(**BODY)))
        await asyncio.wait_for(waiting.wait(), 3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not db["users"].docs and not db["email_otps"].docs and not queue.jobs
        await service.close()
    run(scenario())


def test_cleanup_never_removes_verified_account():
    async def scenario():
        db, queue = DB(), Queue()
        service = SignupService(db, queue, secret=SecretStr(SECRET))
        await service.signup(SignupRequest(**BODY))
        user = next(iter(db["users"].docs.values()))
        otp = next(iter(db["email_otps"].docs.values()))
        user["email_verified"] = True
        await service._cleanup(user["_id"], otp["_id"])
        assert user["_id"] in db["users"].docs
        await service.close()
    run(scenario())
