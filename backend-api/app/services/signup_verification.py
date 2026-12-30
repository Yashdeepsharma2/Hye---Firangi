"""Transactional signup verification. Requires a MongoDB replica set/sharded cluster."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pydantic import SecretStr, ValidationError
from pymongo import ReadPreference
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.security import create_access_token, new_session_id, verify_access_token, verify_verification_value
from app.core.signup_policy import unverified_signup_live
from app.models.email_otp import EmailOTP
from app.models.base import PHONE_LABELS, PhoneLabel

TOKEN_LIFETIME = 3600
MAX_OTP_ATTEMPTS = 5


class VerificationUnavailable(RuntimeError):
    """Verification failed or its transaction outcome is unknown."""


class _ConcurrentChange(Exception):
    """Abort a transaction when its conditional update did not match."""


class SignupVerificationService:
    def __init__(self, db: Any, queue: Any | None, *, secret: SecretStr):
        if len(secret.get_secret_value().encode("utf-8").strip()) < 32:
            raise ValueError("Verification requires a server signing secret")
        self._db = db
        self._queue = queue
        self._secret = secret.get_secret_value()

    async def verify(self, *, email: str, otp: str, phone_label: PhoneLabel = "My phone") -> str | None:
        """Return a token only after commit, or None for any invalid/expired code.

        Each transaction serializes the OTP attempt and user transition. A driver
        retry re-runs the complete callback; an uncertain commit never returns a
        token. Do not retry a request automatically after an unknown outcome.
        """
        if not isinstance(phone_label, str) or phone_label not in PHONE_LABELS:
            raise VerificationUnavailable("Verification is temporarily unavailable")
        session_id = new_session_id()
        token = create_access_token(email=email, role="user", session_id=session_id,
                                    session_version=1, secret=self._secret, ttl_seconds=TOKEN_LIFETIME)
        claims = verify_access_token(token, secret=self._secret)
        expires_at = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)

        async def transition(session: Any) -> str | None:
            now = datetime.now(timezone.utc)
            user = await self._db["users"].find_one({
                "email": email, "email_verified": False, "is_banned": False,
                "active_session_id": None, "session_version": 0,
                "$expr": {"$and": unverified_signup_live()},
            }, session=session)
            if not user or not isinstance(user.get("_id"), ObjectId):
                return None
            user_id = user["_id"]
            generation = user.get("signup_otp_generation", 0)
            if type(generation) is not int or generation < 0:
                raise VerificationUnavailable("Verification is temporarily unavailable")
            # Generation 0 includes Phase 11 records created before this field existed.
            user_generation = {"$in": [0, None]} if generation == 0 else generation
            otp_generation = {"$in": [0, None]} if generation == 0 else generation
            raw = await self._db["email_otps"].find_one({
                "email": email, "purpose": "signup", "user_id": str(user_id),
                "signup_generation": otp_generation,
            }, sort=[("created_at", -1), ("_id", -1)], session=session)
            if raw is None:
                return None
            try:
                record = EmailOTP.model_validate(raw)
            except ValidationError:
                raise VerificationUnavailable("Verification is temporarily unavailable") from None
            if record.used_at is not None or record.expires_at <= now or record.attempts >= MAX_OTP_ATTEMPTS:
                return None
            if not isinstance(record.id, ObjectId):
                raise VerificationUnavailable("Verification is temporarily unavailable")
            match = verify_verification_value(otp, record.otp_hash, secret=self._secret,
                                              purpose="signup", subject=email)
            update: dict[str, Any] = {"$inc": {"attempts": 1}}
            if match:
                update["$set"] = {"used_at": now}
            result = await self._db["email_otps"].update_one({
                "_id": record.id, "email": email, "purpose": "signup", "user_id": str(user_id),
                "signup_generation": otp_generation,
                "used_at": None, "attempts": record.attempts,
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, update, session=session)
            if result.matched_count != 1:
                raise _ConcurrentChange()
            if not match:
                return None
            result = await self._db["users"].update_one({
                "_id": user_id, "email": email, "email_verified": False, "is_banned": False,
                "active_session_id": None, "session_version": 0,
                "signup_otp_generation": user_generation,
                "$expr": {"$and": unverified_signup_live()},
            }, {"$set": {"email_verified": True, "active_session_id": session_id,
                         "session_version": 1, "session_expires_at": expires_at,
                         "session_phone_label": phone_label},
                "$currentDate": {"session_started_at": True, "session_last_activity_at": True},
                "$unset": {"unverified_expires_at": ""}}, session=session)
            if result.matched_count != 1:
                raise _ConcurrentChange()
            # Used only for a best-effort welcome after commit; never returned as data.
            name = user.get("name")
            return name if isinstance(name, str) else ""

        async def execute() -> str | None:
            async with await self._db.client.start_session() as session:
                return await session.with_transaction(
                    transition, read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern("majority"), read_preference=ReadPreference.PRIMARY,
                    max_commit_time_ms=5000,
                )

        try:
            name = await asyncio.wait_for(execute(), timeout=10.0)
        except _ConcurrentChange:
            return None
        except Exception:
            # Includes unsupported standalone MongoDB and uncertain commit results.
            # Never log driver errors or retry an uncertain outcome in application code.
            raise VerificationUnavailable("Verification is temporarily unavailable") from None
        if name is None:
            return None
        if self._queue is not None:
            try:
                self._queue.submit(recipient=email, template="signup_welcome", values={"name": name},
                                   expires_at=datetime.now(timezone.utc) + timedelta(days=1))
            except Exception:
                pass  # Welcome is best-effort; do not roll back or hide a committed session.
        return token
