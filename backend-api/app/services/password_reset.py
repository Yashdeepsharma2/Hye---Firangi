"""Password reset with transactionally consumed OTP and session revocation."""

import asyncio
import hmac
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pydantic import SecretStr, ValidationError
from pymongo import ReadPreference, ReturnDocument
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.security import generate_otp, hash_verification_value, verify_verification_value
from app.models.email_otp import EmailOTP
from app.models.user import User
from app.services.signup import PasswordHashPool

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class ResetUnavailable(RuntimeError):
    """Reset infrastructure failed or its transaction outcome is unknown."""


class _ConcurrentChange(Exception):
    pass


class PasswordResetService:
    def __init__(self, db: Any, queue: Any | None, *, secret: SecretStr):
        key = secret.get_secret_value()
        if len(key.encode("utf-8").strip()) < 32:
            raise ValueError("Reset requires a server signing secret")
        self._db, self._queue, self._secret = db, queue, key
        self._hashers = PasswordHashPool()

    async def close(self) -> None:
        await self._hashers.close()

    async def _transaction(self, callback: Any) -> Any:
        async def execute() -> Any:
            async with await self._db.client.start_session() as session:
                return await session.with_transaction(callback, read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern("majority"), read_preference=ReadPreference.PRIMARY,
                    max_commit_time_ms=5000)
        return await asyncio.wait_for(execute(), timeout=10.0)

    async def request(self, *, email: str) -> None:
        if self._queue is None:
            raise ResetUnavailable("Reset is temporarily unavailable")
        otp_id = ObjectId()

        async def transition(session: Any) -> tuple[str, datetime, str] | None:
            user = await self._db["users"].find_one_and_update({
                "email": email, "email_verified": True, "is_banned": False,
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$email"}, "string"]},
                    {"$eq": [{"$type": "$email_verified"}, "bool"]},
                    {"$eq": [{"$type": "$is_banned"}, "bool"]},
                    {"$in": [{"$type": "$reset_otp_generation"}, ["missing", "int", "long"]]},
                    {"$in": [{"$type": "$reset_otp_sent_at"}, ["missing", "null", "date"]]},
                    {"$lte": [{"$ifNull": ["$reset_otp_sent_at", _EPOCH]},
                              {"$subtract": ["$$NOW", 60000]}]},
                ]},
            }, {"$inc": {"reset_otp_generation": 1}, "$currentDate": {"reset_otp_sent_at": True}},
                return_document=ReturnDocument.AFTER, session=session)
            if user is None:
                return None
            user_id, generation, name = user.get("_id"), user.get("reset_otp_generation"), user.get("name")
            if (not isinstance(user_id, ObjectId) or type(generation) is not int or generation < 1
                    or not isinstance(name, str) or not name.strip()):
                raise ResetUnavailable("Reset is temporarily unavailable")
            previous = await self._db["email_otps"].find({
                "email": email, "purpose": "password_reset", "user_id": str(user_id),
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, {"otp_hash": 1}, session=session).limit(33).to_list(length=33)
            hashes = [item.get("otp_hash") for item in previous]
            if len(hashes) > 32 or any(not isinstance(x, str) or not re.fullmatch(r"[0-9a-f]{64}", x) for x in hashes):
                raise ResetUnavailable("Reset is temporarily unavailable")
            for _ in range(16):
                otp = generate_otp()
                digest = hash_verification_value(otp, secret=self._secret, purpose="password_reset", subject=email)
                if not any(hmac.compare_digest(digest, old) for old in hashes):
                    break
            else:
                raise ResetUnavailable("Reset is temporarily unavailable")
            now = datetime.now(timezone.utc)
            expiry = now + timedelta(minutes=10)
            record = EmailOTP(_id=otp_id, email=email, purpose="password_reset", user_id=str(user_id),
                              reset_generation=generation, otp_hash=digest, created_at=now, expires_at=expiry)
            await self._db["email_otps"].insert_one(record.to_mongo(), session=session)
            return name, expiry, otp

        try:
            result = await self._transaction(transition)
            if result is not None:
                name, expiry, otp = result
                self._queue.submit(recipient=email, template="password_reset_otp",
                                   values={"name": name, "otp": otp, "expires_minutes": 10}, expires_at=expiry)
        except Exception:
            raise ResetUnavailable("Reset is temporarily unavailable") from None

    async def confirm(self, *, email: str, otp: str, new_password: str) -> bool:
        # Bound expensive hashing before opening a transaction. Do not release a
        # worker slot on cancellation while Argon2 is still running.
        try:
            new_hash = await self._hashers.hash(new_password)
        except Exception:
            raise ResetUnavailable("Reset is temporarily unavailable") from None

        async def transition(session: Any) -> bool:
            raw_user = await self._db["users"].find_one({"email": email, "email_verified": True,
                                                        "is_banned": False}, session=session)
            if raw_user is None:
                return False
            try:
                user = User.model_validate(raw_user)
            except ValidationError:
                raise ResetUnavailable("Reset is temporarily unavailable") from None
            if not isinstance(user.id, ObjectId) or user.session_version >= 2**63 - 1:
                raise ResetUnavailable("Reset is temporarily unavailable")
            generation = user.reset_otp_generation
            if generation < 1:
                return False
            binding = {"email": email, "purpose": "password_reset", "user_id": str(user.id),
                       "reset_generation": generation}
            raw = await self._db["email_otps"].find_one(binding, session=session)
            if raw is None:
                return False
            try:
                record = EmailOTP.model_validate(raw)
            except ValidationError:
                raise ResetUnavailable("Reset is temporarily unavailable") from None
            now = datetime.now(timezone.utc)
            if (not isinstance(record.id, ObjectId) or record.used_at is not None or record.attempts >= 5
                    or record.expires_at <= now):
                return False
            matched = verify_verification_value(otp, record.otp_hash, secret=self._secret,
                                                 purpose="password_reset", subject=email)
            update: dict[str, Any] = {"$inc": {"attempts": 1}}
            if matched:
                update["$set"] = {"used_at": now}
            changed = await self._db["email_otps"].update_one({
                **binding, "_id": record.id, "used_at": None, "attempts": record.attempts,
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, update, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            if not matched:
                return False
            changed = await self._db["users"].update_one({
                "_id": user.id, "email": email, "email_verified": True, "is_banned": False,
                "reset_otp_generation": generation, "session_version": user.session_version,
                "password_hash": user.password_hash,
            }, {"$set": {"password_hash": new_hash, "active_session_id": None,
                         "session_expires_at": None, "session_last_activity_at": None, "session_started_at": None, "session_phone_label": None},
                "$inc": {"session_version": 1}}, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            return True

        try:
            return await self._transaction(transition)
        except _ConcurrentChange:
            return False
        except Exception:
            raise ResetUnavailable("Reset is temporarily unavailable") from None
