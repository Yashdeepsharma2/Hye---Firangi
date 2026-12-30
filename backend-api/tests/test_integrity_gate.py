"""Unattested metadata gate, nonce consumption and privacy-limited alert tests."""
import asyncio
import copy
import os
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.core.active_session import ActiveSession, require_active_session
from app.core.rate_limiter import Decision
from app.db.mongo import create_indexes
from app.main import create_app
from app.models.app_release import AppRelease
from app.models.integrity import IntegrityEvidence
from app.services.integrity_check import IntegrityCheckService, IntegrityRejected, IntegrityUnavailable
from test_active_session import active_record, token_for, guard, GuardDB
from test_login import EMAIL, SECRET
from test_session_transfer import FakeLimiter
from test_signup_verification import FakeQueue, run

APK, CERT, DEX = "a" * 64, "b" * 64, "c" * 64


def release(**extra):
    values = dict(version_code=7, version_name="1.0", min_required_version=6, is_published=True,
                  github_release_apk_url="https://github.com/example/project/releases/download/v1/app.apk",
                  expected_apk_sha256=APK, expected_cert_sha256=CERT, expected_dex_sha256=DEX)
    values.update(extra)
    return AppRelease(**values).to_mongo()


def principal():
    doc = active_record()
    return ActiveSession(user_id=doc["_id"], email=doc["email"], session_id=doc["active_session_id"],
                         session_version=doc["session_version"], session_expires_at=doc["session_expires_at"],
                         token_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10))


def evidence(nonce, **overrides):
    values = dict(nonce=nonce, package_name="com.firangi.agent", version_code=7, apk_sha256=APK,
                  cert_sha256=CERT, dex_sha256=DEX, debuggable=False, debugger_detected=False,
                  instrumentation_detected=False, native_available=True)
    values.update(overrides)
    return IntegrityEvidence(**values)


class Collection:
    def __init__(self, db, name): self.db, self.name = db, name
    def with_options(self, **kwargs): self.db.options.append((self.name, kwargs)); return self
    async def insert_one(self, doc):
        if self.db.failure == self.name: raise RuntimeError("private write")
        self.db.docs[self.name].append(copy.deepcopy(doc))
        return SimpleNamespace(acknowledged=True)
    async def find_one_and_delete(self, query, **kwargs):
        if self.db.failure == self.name: raise RuntimeError("private failure")
        async with self.db.lock:
            for item in self.db.docs[self.name]:
                if (all(item.get(key) == value for key, value in query.items() if key != "$expr") and
                        item["expires_at"] > datetime.now(timezone.utc)):
                    self.db.docs[self.name].remove(item)
                    return item
        return None
    async def find_one(self, query, projection=None, sort=None):
        if self.db.failure == self.name: raise RuntimeError("private read")
        entries = [x for x in self.db.docs[self.name] if all(x.get(k) == v for k, v in query.items())]
        if sort: entries.sort(key=lambda x: x["version_code"], reverse=True)
        return copy.deepcopy(entries[0]) if entries else None
    async def count_documents(self, query, limit):
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)
        return min(limit, sum(x.get("subject_digest") == query["subject_digest"] and x["created_at"] > cutoff
                              for x in self.db.docs[self.name]))


class DB:
    def __init__(self):
        self.docs = {"integrity_nonces": [], "tamper_events": [], "app_releases": [release()],
                     "owner_config": [{"_id": "primary", "alert_email": "alerts@example.com"}]}
        self.options, self.failure, self.lock = [], None, asyncio.Lock()
    def __getitem__(self, key): return Collection(self, key)


def service(db, queue=None, cert=CERT):
    return IntegrityCheckService(db, queue, secret=SecretStr(SECRET), package="com.firangi.agent", cert=cert)


def test_challenge_bound_to_session_and_single_use_under_concurrency():
    async def scenario():
        db, user = DB(), principal()
        svc = service(db)
        token = await svc.challenge(user)
        assert token not in repr(db.docs["integrity_nonces"])
        async def check():
            try:
                await svc.check(user, evidence(token))
                return True
            except IntegrityRejected:
                return False
        assert sum(await asyncio.gather(*(check() for _ in range(6)))) == 1
        assert len(db.docs["tamper_events"]) == 5
        assert all(event["reason"] == "invalid_nonce" for event in db.docs["tamper_events"])
        assert all(event["user_email"] is None and event["ip"] is None for event in db.docs["tamper_events"])
        assert any(opt.get("write_concern").document == {"w": "majority"}
                   for _, opt in db.options if opt.get("write_concern"))
    run(scenario())


def test_wrong_session_cannot_consume_challenge_and_expiry_rejected():
    from dataclasses import replace
    async def scenario():
        db, user = DB(), principal()
        svc = service(db)
        nonce = await svc.challenge(user)
        with pytest.raises(IntegrityRejected):
            await svc.check(replace(user, session_id=str(uuid.uuid4())), evidence(nonce))
        await svc.check(user, evidence(nonce))
        nonce = await svc.challenge(user)
        db.docs["integrity_nonces"][0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        with pytest.raises(IntegrityRejected): await svc.check(user, evidence(nonce))
    run(scenario())


@pytest.mark.parametrize("overrides,reason", [
    ({"package_name": "other.example"}, "metadata_mismatch"),
    ({"version_code": 1}, "metadata_mismatch"), ({"apk_sha256": "d" * 64}, "metadata_mismatch"),
    ({"cert_sha256": "d" * 64}, "metadata_mismatch"), ({"dex_sha256": "d" * 64}, "metadata_mismatch"),
    ({"debuggable": True}, "untrusted_signals"), ({"debugger_detected": True}, "untrusted_signals"),
    ({"instrumentation_detected": True}, "untrusted_signals"), ({"native_available": False}, "untrusted_signals"),
])
def test_invalid_reports_are_rejected_and_recorded(overrides, reason):
    async def scenario():
        db, user = DB(), principal()
        svc = service(db)
        nonce = await svc.challenge(user)
        with pytest.raises(IntegrityRejected): await svc.check(user, evidence(nonce, **overrides))
        assert db.docs["tamper_events"][0]["reason"] == reason
        assert EMAIL not in repr(db.docs["tamper_events"]) and nonce not in repr(db.docs["tamper_events"])
    run(scenario())


def test_no_published_or_incomplete_metadata_and_database_failures_fail_closed():
    async def scenario():
        for kind in ("missing", "incomplete", "cert", "nonce_storage", "event_storage"):
            db, user = DB(), principal()
            svc = service(db, cert="" if kind == "cert" else CERT)
            if kind == "missing": db.docs["app_releases"] = []
            if kind == "incomplete": db.docs["app_releases"][0]["expected_dex_sha256"] = None
            nonce = await svc.challenge(user)
            if kind == "nonce_storage": db.failure = "integrity_nonces"
            if kind == "event_storage": db.failure = "tamper_events"
            with pytest.raises(IntegrityUnavailable):
                await svc.check(user, evidence(nonce, apk_sha256="d" * 64 if kind == "event_storage" else APK))
    run(scenario())


def test_repeated_rejection_alert_is_throttled_and_has_no_account_data(monkeypatch):
    calls = []
    class Limiter:
        def __init__(self, db): pass
        async def hit(self, bucket, rule):
            calls.append((bucket, rule.limit))
            # First subject hit allowed, subsequent hits denied.
            return Decision(len(calls) <= 2)
    monkeypatch.setattr("app.services.integrity_check.MongoWindowStore", Limiter)
    async def scenario():
        db, user, queue = DB(), principal(), FakeQueue()
        svc = service(db, queue)
        for _ in range(4):
            nonce = await svc.challenge(user)
            with pytest.raises(IntegrityRejected): await svc.check(user, evidence(nonce, apk_sha256="d" * 64))
        assert len(queue.jobs) == 1 and queue.jobs[0]["template"] == "integrity_warning"
        assert EMAIL not in repr(queue.jobs) and user.session_id not in repr(queue.jobs)
        assert [limit for _, limit in calls] == [1, 5, 1]
    run(scenario())


def test_http_guard_rate_limit_and_no_attestation_claim():
    user = principal()
    app = create_app(Settings(_env_file=None))
    app.dependency_overrides[require_active_session] = lambda: user
    app.state.rate_limiter = FakeLimiter()
    db = DB()
    app.state.integrity_service = service(db)
    client = TestClient(app, client=("127.0.0.1", 1))
    r = client.post("/integrity/challenge")
    assert r.status_code == 201 and r.headers["cache-control"] == "no-store"
    payload = evidence(r.json()["nonce"]).model_dump()
    r = client.post("/integrity/check", json=payload)
    assert r.status_code == 200 and r.json() == {"status": "metadata_match_unverified", "attested": False}
    r = client.post("/integrity/check", json=payload)
    assert r.status_code == 403 and r.json()["error"]["code"] == "INVALID_APP_INTEGRITY"
    assert EMAIL not in r.text and payload["nonce"] not in r.text
    assert app.state.rate_limiter.calls == ["integrity_challenge", "integrity_check", "integrity_check"]
    app.dependency_overrides.clear()
    assert client.post("/integrity/challenge").status_code == 401


def test_strict_evidence_validation():
    with pytest.raises(ValidationError): evidence("x" * 43, debuggable=1)
    with pytest.raises(ValidationError): evidence("x" * 43 + "\n")
    with pytest.raises(ValidationError): evidence("x" * 43, additional="ignored")
    with pytest.raises(ValidationError): evidence("x" * 43, apk_sha256=APK + "\n")


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="isolated replica set required")
def test_live_nonce_single_use():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True, serverSelectionTimeoutMS=5000)
        db = client["firangi_integrity_test_" + uuid.uuid4().hex]
        try:
            await create_indexes(db)
            await db.app_releases.insert_one(release())
            svc, user = service(db), principal()
            nonce = await svc.challenge(user)
            await svc.check(user, evidence(nonce))
            with pytest.raises(IntegrityRejected): await svc.check(user, evidence(nonce))
        finally:
            await client.drop_database(db.name)
            client.close()
    run(scenario())


def test_integrity_release_read_failure_cancels_sibling_and_stays_unavailable():
    async def scenario():
        db, user = DB(), principal(); svc = service(db); nonce = await svc.challenge(user)
        started, cancelled = asyncio.Event(), asyncio.Event()
        class Releases:
            def with_options(self, **kwargs): return self
            async def find_one(self, query, sort=None):
                if sort is None:
                    await started.wait()
                    raise RuntimeError("private database failure")
                started.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    cancelled.set()
        class Wrap:
            def __getitem__(self, name): return Releases() if name == "app_releases" else db[name]
        svc = service(Wrap())
        with pytest.raises(IntegrityUnavailable) as error:
            await svc.check(user, evidence(nonce))
        assert "private" not in str(error.value)
        assert cancelled.is_set() and not db.docs["integrity_nonces"]
        assert not db.docs["tamper_events"]
    run(scenario())


def test_integrity_release_reads_cancel_when_parent_is_cancelled():
    from app.services.integrity_check import _read_releases
    async def scenario():
        started = [asyncio.Event(), asyncio.Event()]; stopped = [asyncio.Event(), asyncio.Event()]
        class Releases:
            async def find_one(self, query, sort=None):
                index = int(sort is not None)
                started[index].set()
                try:
                    await asyncio.Event().wait()
                finally:
                    stopped[index].set()
        task = asyncio.create_task(_read_releases(Releases(), 7))
        await asyncio.wait_for(asyncio.gather(*(event.wait() for event in started)), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError): await task
        assert all(event.is_set() for event in stopped)
    run(scenario())


def test_integrity_release_reads_accept_motor_style_futures():
    from app.services.integrity_check import _read_releases
    async def scenario():
        class Releases:
            def find_one(self, query, sort=None):
                future = asyncio.get_running_loop().create_future()
                future.set_result({"which": "latest" if sort else "current"})
                return future
        assert await _read_releases(Releases(), 7) == ({"which": "current"}, {"which": "latest"})
    run(scenario())


def test_integrity_failure_cancels_motor_style_future_sibling():
    from app.services.integrity_check import _read_releases
    async def scenario():
        futures = []
        class Releases:
            def find_one(self, query, sort=None):
                future = asyncio.get_running_loop().create_future()
                futures.append(future)
                if sort is None:
                    asyncio.get_running_loop().call_soon(future.set_exception, RuntimeError("private"))
                return future
        with pytest.raises(ExceptionGroup):
            await _read_releases(Releases(), 7)
        assert len(futures) == 2 and futures[1].cancelled()
    run(scenario())
