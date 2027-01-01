"""Password-authenticated, OTP-bound session transfer (MongoDB transactions)."""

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

from app.core.security import (create_access_token, generate_otp, hash_verification_value,
                               new_session_id, verify_access_token, verify_verification_value)
from app.models.base import PHONE_LABELS, PhoneLabel
from app.core.session_policy import USER_IDLE_MS, idle_live
from app.models.email_otp import EmailOTP
from app.models.user import User

TOKEN_LIFETIME = 3600
MAX_ATTEMPTS = 5
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class TransferUnavailable(RuntimeError):
    """Transfer infrastructure failed or a transaction outcome is unknown."""


class _ConcurrentChange(Exception):
    """Abort the transaction on a changed conditional update."""


class SessionTransferService:
    def __init__(self, db: Any, queue: Any | None, *, secret: SecretStr):
        key = secret.get_secret_value()
        if len(key.encode("utf-8").strip()) < 32:
            raise ValueError("Transfer requires a server signing secret")
        self._db, self._queue, self._secret = db, queue, key

    @staticmethod
    def _identity(user: User) -> dict[str, Any] | None:
        if (not isinstance(user.id, ObjectId) or not user.email_verified or user.is_banned
                or user.active_session_id is None or user.session_version < 1
                or user.session_version >= 2**63 - 1 or user.session_expires_at is None):
            return None
        return {"_id": user.id, "email": user.email, "password_hash": user.password_hash,
                "email_verified": True, "is_banned": False, "session_version": user.session_version,
                "active_session_id": user.active_session_id}

    @staticmethod
    def _identity_types() -> list[dict[str, Any]]:
        # Scalar equality in MongoDB also matches array elements. The password-
        # authenticated snapshot can become stale before the transaction starts.
        return [
            {"$eq": [{"$type": "$email"}, "string"]},
            {"$eq": [{"$type": "$password_hash"}, "string"]},
            {"$eq": [{"$type": "$email_verified"}, "bool"]},
            {"$eq": [{"$type": "$is_banned"}, "bool"]},
            {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
            {"$eq": [{"$type": "$active_session_id"}, "string"]},
            {"$eq": [{"$type": "$session_expires_at"}, "date"]},
        ]

    async def _run_transaction(self, callback: Any) -> Any:
        async def execute() -> Any:
            async with await self._db.client.start_session() as session:
                return await session.with_transaction(callback, read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern("majority"), read_preference=ReadPreference.PRIMARY,
                    max_commit_time_ms=5000)
        return await asyncio.wait_for(execute(), timeout=10.0)

    async def start(self, user: User) -> None:
        """Create a code for the password-authenticated current session and enqueue it.

        Missing/expired sessions and cooldowns are silent no-ops. A queue failure
        after commit leaves the prior generation invalid and is not rolled back.
        """
        if self._queue is None:
            raise TransferUnavailable("Transfer is temporarily unavailable")
        identity = self._identity(user)
        if identity is None:
            return
        otp_id = ObjectId()

        async def transition(session: Any) -> tuple[str, datetime, str] | None:
            current = await self._db["users"].find_one_and_update({
                **identity, "$expr": {"$and": [
                    *self._identity_types(),
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                    *idle_live(USER_IDLE_MS),
                    {"$in": [{"$type": "$transfer_otp_sent_at"}, ["missing", "null", "date"]]},
                    {"$in": [{"$type": "$transfer_otp_generation"}, ["missing", "int", "long"]]},
                    {"$lte": [{"$ifNull": ["$transfer_otp_sent_at", _EPOCH]},
                              {"$subtract": ["$$NOW", 60000]}]},
                ]},
            }, {"$inc": {"transfer_otp_generation": 1}, "$currentDate": {"transfer_otp_sent_at": True}},
                return_document=ReturnDocument.AFTER, session=session)
            if current is None:
                return None
            generation, expiry = current.get("transfer_otp_generation"), current.get("session_expires_at")
            if type(generation) is not int or generation < 1 or not isinstance(expiry, datetime) or expiry.utcoffset() is None:
                raise TransferUnavailable("Transfer is temporarily unavailable")
            previous = await self._db["email_otps"].find({
                "email": user.email, "purpose": "session_transfer", "user_id": str(user.id),
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, {"otp_hash": 1}, session=session).limit(33).to_list(length=33)
            if len(previous) > 32:
                raise TransferUnavailable("Transfer is temporarily unavailable")
            hashes = [item.get("otp_hash") for item in previous]
            if any(not isinstance(x, str) or not re.fullmatch(r"[0-9a-f]{64}", x) for x in hashes):
                raise TransferUnavailable("Transfer is temporarily unavailable")
            for _ in range(16):
                otp = generate_otp()
                digest = hash_verification_value(otp, secret=self._secret,
                                                 purpose="session_transfer", subject=user.email)
                if not any(hmac.compare_digest(digest, old) for old in hashes):
                    break
            else:
                raise TransferUnavailable("Transfer is temporarily unavailable")
            now = datetime.now(timezone.utc)
            # The code cannot outlive the session to which it is bound.
            otp_expiry = min(now + timedelta(minutes=10), expiry.astimezone(timezone.utc))
            if otp_expiry <= now:
                raise TransferUnavailable("Transfer is temporarily unavailable")
            record = EmailOTP(_id=otp_id, email=user.email, purpose="session_transfer", user_id=str(user.id),
                              transfer_generation=generation, bound_session_version=user.session_version,
                              bound_session_id=user.active_session_id, otp_hash=digest,
                              created_at=now, expires_at=otp_expiry)
            await self._db["email_otps"].insert_one(record.to_mongo(), session=session)
            return user.name, otp_expiry, otp

        try:
            result = await self._run_transaction(transition)
        except Exception:
            raise TransferUnavailable("Transfer is temporarily unavailable") from None
        if result is None:
            return
        name, expiry, otp = result
        try:
            self._queue.submit(recipient=user.email, template="session_transfer_otp",
                               values={"name": name, "otp": otp, "expires_minutes": 10}, expires_at=expiry)
        except Exception:
            raise TransferUnavailable("Transfer is temporarily unavailable") from None

    async def confirm(self, user: User, *, otp: str, phone_label: PhoneLabel) -> str | None:
        """Consume one matching code and replace the bound session in one transaction."""
        if not isinstance(phone_label, str) or phone_label not in PHONE_LABELS:
            raise TransferUnavailable("Transfer is temporarily unavailable")
        identity = self._identity(user)
        if identity is None:
            return None
        new_id, new_version = new_session_id(), user.session_version + 1
        token = create_access_token(email=user.email, role="user", session_id=new_id,
                                    session_version=new_version, secret=self._secret, ttl_seconds=TOKEN_LIFETIME)
        expires_at = datetime.fromtimestamp(verify_access_token(token, secret=self._secret)["exp"], tz=timezone.utc)

        async def transition(session: Any) -> bool:
            now = datetime.now(timezone.utc)
            current = await self._db["users"].find_one({
                **identity, "$expr": {"$and": [*self._identity_types(),
                    {"$gt": ["$session_expires_at", "$$NOW"]}, *idle_live(USER_IDLE_MS)]},
            }, session=session)
            if current is None:
                return False
            generation = current.get("transfer_otp_generation", 0)
            if type(generation) is not int or generation < 0:
                raise TransferUnavailable("Transfer is temporarily unavailable")
            if generation == 0:
                return False
            binding = {"email": user.email, "purpose": "session_transfer", "user_id": str(user.id),
                       "transfer_generation": generation, "bound_session_version": user.session_version,
                       "bound_session_id": user.active_session_id}
            raw = await self._db["email_otps"].find_one(binding, sort=[("created_at", -1), ("_id", -1)], session=session)
            if raw is None:
                return False
            try:
                record = EmailOTP.model_validate(raw)
            except ValidationError:
                raise TransferUnavailable("Transfer is temporarily unavailable") from None
            if (not isinstance(record.id, ObjectId) or record.used_at is not None or
                    record.attempts >= MAX_ATTEMPTS or record.expires_at <= now):
                return False
            match = verify_verification_value(otp, record.otp_hash, secret=self._secret,
                                              purpose="session_transfer", subject=user.email)
            update: dict[str, Any] = {"$inc": {"attempts": 1}}
            if match:
                update["$set"] = {"used_at": now}
            changed = await self._db["email_otps"].update_one({
                **binding, "_id": record.id, "used_at": None, "attempts": record.attempts,
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, update, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            if not match:
                return False
            changed = await self._db["users"].update_one({
                **identity, "transfer_otp_generation": generation,
                "$expr": {"$and": [{"$gt": ["$session_expires_at", "$$NOW"]}, *idle_live(USER_IDLE_MS)]},
            }, {"$set": {"active_session_id": new_id, "session_version": new_version,
                         "session_expires_at": expires_at, "session_phone_label": phone_label},
                "$currentDate": {"session_started_at": True, "session_last_activity_at": True}}, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            return True

        try:
            changed = await self._run_transaction(transition)
        except _ConcurrentChange:
            return None
        except Exception:
            raise TransferUnavailable("Transfer is temporarily unavailable") from None
        if not changed:
            return None
        if self._queue is not None:
            try:
                self._queue.submit(recipient=user.email, template="session_transfer_alert",
                                   values={"name": user.name, "phone_label": phone_label},
                                   expires_at=datetime.now(timezone.utc) + timedelta(days=1))
            except Exception:
                pass  # A notification failure must not hide or undo a committed session.
        return token
