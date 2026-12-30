"""Transactional resend for unverified signup accounts only."""

import asyncio
import hmac
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pydantic import SecretStr
from pymongo import ReadPreference, ReturnDocument
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.security import generate_otp, hash_verification_value
from app.core.signup_policy import signup_resend_cooldown_types, unverified_signup_live
from app.models.email_otp import EmailOTP


class ResendUnavailable(RuntimeError):
    """Resend failed or its transaction outcome is unknown."""


class SignupResendService:
    def __init__(self, db: Any, queue: Any, *, secret: SecretStr):
        value = secret.get_secret_value()
        if len(value.encode("utf-8").strip()) < 32:
            raise ValueError("Resend requires a server signing secret")
        self._db, self._queue, self._secret = db, queue, value

    async def resend(self, *, email: str) -> None:
        """Commit a new generation at most once per cooldown, then enqueue mail.

        No account state is exposed by the result. A failed/uncertain commit or
        queue submission cannot be safely retried automatically. Mail is volatile.
        """
        otp_id = ObjectId()

        async def transition(session: Any) -> tuple[str, datetime, str] | None:
            # MongoDB server time decides the 60s cooldown and account expiry.
            user = await self._db["users"].find_one_and_update({
                "email": email, "email_verified": False, "is_banned": False,
                "active_session_id": None, "session_version": 0,
                "$expr": {"$and": [
                    *unverified_signup_live(), *signup_resend_cooldown_types(),
                    {"$lte": [{"$ifNull": ["$signup_otp_sent_at", "$created_at"]},
                              {"$subtract": ["$$NOW", 60000]}]},
                ]},
            }, {"$inc": {"signup_otp_generation": 1}, "$currentDate": {"signup_otp_sent_at": True}},
                return_document=ReturnDocument.AFTER, session=session)
            if user is None:
                return None
            user_id, generation, name = user.get("_id"), user.get("signup_otp_generation"), user.get("name")
            if (not isinstance(user_id, ObjectId) or type(generation) is not int or generation < 1
                    or not isinstance(name, str) or not name.strip()):
                raise ResendUnavailable("Resend is temporarily unavailable")
            # Avoid repeating any still-unexpired code for this account. Bound
            # the read and fail closed if data exceeds the expected rate limits.
            previous = await self._db["email_otps"].find({
                "email": email, "purpose": "signup", "user_id": str(user_id),
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, {"otp_hash": 1}, session=session).limit(33).to_list(length=33)
            if len(previous) > 32:
                raise ResendUnavailable("Resend is temporarily unavailable")
            hashes = [entry.get("otp_hash") for entry in previous]
            if any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) for value in hashes):
                raise ResendUnavailable("Resend is temporarily unavailable")
            for _ in range(16):
                otp = generate_otp()
                digest = hash_verification_value(otp, secret=self._secret, purpose="signup", subject=email)
                if not any(hmac.compare_digest(digest, old) for old in hashes):
                    break
            else:
                raise ResendUnavailable("Resend is temporarily unavailable")
            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(minutes=10)
            record = EmailOTP(_id=otp_id, email=email, purpose="signup", user_id=str(user_id),
                              signup_generation=generation, otp_hash=digest,
                              created_at=now, expires_at=expires_at)
            await self._db["email_otps"].insert_one(record.to_mongo(), session=session)
            return name, expires_at, otp

        async def execute() -> tuple[str, datetime, str] | None:
            async with await self._db.client.start_session() as session:
                return await session.with_transaction(transition, read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern("majority"), read_preference=ReadPreference.PRIMARY,
                    max_commit_time_ms=5000)

        try:
            queued = await asyncio.wait_for(execute(), timeout=10.0)
        except Exception:
            raise ResendUnavailable("Resend is temporarily unavailable") from None
        if queued is None:
            return
        name, expires_at, otp = queued
        try:
            self._queue.submit(recipient=email, template="signup_otp",
                               values={"name": name, "otp": otp, "expires_minutes": 10},
                               expires_at=expires_at)
        except Exception:
            # Commit already happened: never reactivate the previous code or roll
            # back an uncertain mail outcome. A later resend is the only recovery.
            raise ResendUnavailable("Resend is temporarily unavailable") from None
