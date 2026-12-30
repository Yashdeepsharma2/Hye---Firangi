"""Nonce-bound metadata comparison, explicitly not client attestation."""
import asyncio
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import SecretStr
from pymongo import ReadPreference
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.active_session import ActiveSession
from app.core.email import canonical_email
from app.core.rate_limiter import MongoWindowStore, Rule
from app.models.app_release import AppRelease
from app.models.integrity import IntegrityEvidence
from app.models.tamper_event import TamperEvent


async def _read_releases(releases: Any, version_code: int) -> tuple[Any, Any]:
    """Concurrent bounded-by-caller reads with no orphaned sibling on failure."""
    # Motor returns Futures, but TaskGroup.create_task accepts coroutines only.
    async def current_read() -> Any:
        return await releases.find_one({"version_code": version_code, "is_published": True})

    async def latest_read() -> Any:
        return await releases.find_one({"is_published": True}, sort=[("version_code", -1)])

    async with asyncio.TaskGroup() as group:
        current = group.create_task(current_read())
        latest = group.create_task(latest_read())
    return current.result(), latest.result()


class IntegrityUnavailable(RuntimeError):
    pass


class IntegrityRejected(Exception):
    pass


class IntegrityCheckService:
    def __init__(self, db: Any, queue: Any | None, *, secret: SecretStr, package: str, cert: str):
        key = secret.get_secret_value().encode("utf-8")
        if len(key.strip()) < 32:
            raise ValueError("Integrity checks require a server secret")
        self._db, self._queue, self._key = db, queue, key
        self._package, self._cert = package, cert

    def _subject(self, session: ActiveSession) -> str:
        return hmac.new(self._key, ("firangi-integrity-subject-v1:" + str(session.user_id)).encode(), hashlib.sha256).hexdigest()

    def _nonces(self) -> Any:
        return self._db["integrity_nonces"].with_options(write_concern=WriteConcern("majority"))

    async def challenge(self, session: ActiveSession) -> str:
        nonce = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        try:
            result = await asyncio.wait_for(self._nonces().insert_one({
                "_id": hashlib.sha256(nonce.encode("ascii")).hexdigest(),
                "user_id": session.user_id, "session_id": session.session_id,
                "session_version": session.session_version, "expires_at": now + timedelta(seconds=90),
            }), timeout=5)
            if not result.acknowledged:
                raise IntegrityUnavailable()
        except Exception:
            raise IntegrityUnavailable("Integrity check unavailable") from None
        return nonce

    async def _record_rejection(self, session: ActiveSession, reason: str, version: int) -> None:
        subject = self._subject(session)
        now = datetime.now(timezone.utc)
        event = TamperEvent(subject_digest=subject, reason=reason, version_code=version,
                            created_at=now, expires_at=now + timedelta(days=30))
        try:
            events = self._db["tamper_events"].with_options(write_concern=WriteConcern("majority"))
            result = await asyncio.wait_for(events.insert_one(event.to_mongo()), timeout=5)
            if not result.acknowledged:
                raise IntegrityUnavailable()
        except Exception:
            raise IntegrityUnavailable("Integrity check unavailable") from None
        if self._queue is None:
            return
        # Alerting is best effort and throttled independently. Nothing here can
        # turn a failed report into an accepted one, or send raw evidence.
        try:
            count = await asyncio.wait_for(events.count_documents({"subject_digest": subject,
                "$expr": {"$gt": ["$created_at", {"$subtract": ["$$NOW", 900000]}]}}, limit=3), timeout=3)
            if count < 3:
                return
            bucket = hmac.new(self._key, ("firangi-integrity-alert-v1:" + subject).encode(), hashlib.sha256).hexdigest()
            limiter = MongoWindowStore(self._db)
            if not (await limiter.hit(bucket, Rule(1, 3600))).allowed:
                return
            global_bucket = hmac.new(self._key, b"firangi-integrity-alert-global-v1", hashlib.sha256).hexdigest()
            if not (await limiter.hit(global_bucket, Rule(5, 3600))).allowed:
                return
            owner = await asyncio.wait_for(self._db["owner_config"].find_one({"_id": "primary"}, {"alert_email": 1}), timeout=3)
            if not isinstance(owner, dict) or not isinstance(owner.get("alert_email"), str):
                return
            recipient = canonical_email(owner["alert_email"])
            self._queue.submit(recipient=recipient, template="integrity_warning",
                values={"reason": "Repeated rejected reports", "app_version": str(version),
                        "detected_at": now.isoformat()}, expires_at=now + timedelta(hours=1))
        except Exception:
            pass

    async def check(self, session: ActiveSession, data: IntegrityEvidence) -> None:
        digest = hashlib.sha256(data.nonce.encode("ascii")).hexdigest()
        try:
            consumed = await asyncio.wait_for(self._nonces().find_one_and_delete({
                "_id": digest, "user_id": session.user_id, "session_id": session.session_id,
                "session_version": session.session_version,
                "$expr": {"$and": [{"$eq": [{"$type": "$expires_at"}, "date"]},
                                    {"$gt": ["$expires_at", "$$NOW"]}]},
            }, maxTimeMS=3000), timeout=5)
        except Exception:
            raise IntegrityUnavailable("Integrity check unavailable") from None
        if consumed is None:
            await self._record_rejection(session, "invalid_nonce", data.version_code)
            raise IntegrityRejected()
        try:
            releases = self._db["app_releases"].with_options(read_preference=ReadPreference.PRIMARY,
                                                            read_concern=ReadConcern("majority"))
            raw, latest_raw = await asyncio.wait_for(_read_releases(releases, data.version_code), timeout=5)
            latest = AppRelease.model_validate(latest_raw) if latest_raw is not None else None
            release = AppRelease.model_validate(raw) if raw is not None else None
            if (latest is None or not latest.is_published or not self._cert
                    or latest.min_required_version > latest.version_code):
                raise IntegrityUnavailable()
            if release is not None and (not release.is_published or not release.expected_dex_sha256):
                raise IntegrityUnavailable()
        except Exception:
            raise IntegrityUnavailable("Integrity check unavailable") from None
        reason = None
        if (release is None or data.version_code < latest.min_required_version or
                data.package_name != self._package or data.cert_sha256 != self._cert or
                data.cert_sha256 != release.expected_cert_sha256 or data.apk_sha256 != release.expected_apk_sha256 or
                data.dex_sha256 != release.expected_dex_sha256):
            reason = "metadata_mismatch"
        elif data.debuggable or data.debugger_detected or data.instrumentation_detected or not data.native_available:
            reason = "untrusted_signals"
        if reason:
            await self._record_rejection(session, reason, data.version_code)
            raise IntegrityRejected()
        # No attestation provider: matching data remains entirely client-controlled.
