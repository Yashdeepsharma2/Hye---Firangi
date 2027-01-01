"""Experimental owner authentication; owner route authorization is separate."""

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
from app.models.email_otp import EmailOTP
from app.models.owner import Owner
from app.services.login import PasswordVerifyPool, _DUMMY_HASH

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_TOKEN_SECONDS = 900


class OwnerLoginUnavailable(RuntimeError):
    """Owner authentication failed or a write outcome is unknown."""


class InvalidOwnerCredentials(Exception):
    """Generic authentication failure."""


class _ConcurrentChange(Exception):
    pass


def _legacy_value(value: int) -> Any:
    return {"$in": [0, None]} if value == 0 else value


def _identity(owner: Owner) -> dict[str, Any]:
    """Match the authenticated snapshot, including strict scalar types.

    Missing legacy fields are allowed only when the validated default is used.
    A config/password/session change after Argon2 verification defeats this CAS.
    """
    return {"_id": "primary", "email": owner.email, "password_hash": owner.password_hash,
            "is_owner": True, "email_2fa_enabled": True if owner.email_2fa_enabled else {"$in": [False, None]},
            "session_version": _legacy_value(owner.session_version),
            "owner_otp_generation": _legacy_value(owner.owner_otp_generation)}


def _types() -> list[dict[str, Any]]:
    return [
        {"$eq": [{"$type": "$email"}, "string"]},
        {"$eq": [{"$type": "$password_hash"}, "string"]},
        {"$eq": [{"$type": "$is_owner"}, "bool"]},
        {"$in": [{"$type": "$email_2fa_enabled"}, ["bool", "missing"]]},
        {"$in": [{"$type": "$session_version"}, ["int", "long", "missing"]]},
        {"$in": [{"$type": "$owner_otp_generation"}, ["int", "long", "missing"]]},
    ]


class OwnerLoginService:
    def __init__(self, db: Any, queue: Any | None, *, secret: SecretStr):
        key = secret.get_secret_value()
        if len(key.encode("utf-8").strip()) < 32:
            raise ValueError("Owner login requires a server signing secret")
        self._db, self._queue, self._secret = db, queue, key
        self._workers = PasswordVerifyPool()

    async def close(self) -> None:
        await self._workers.close()

    def _owners(self) -> Any:
        return self._db["owner_config"].with_options(read_preference=ReadPreference.PRIMARY,
            read_concern=ReadConcern("majority"), write_concern=WriteConcern("majority"))

    async def authenticate(self, email: str, password: str) -> Owner:
        try:
            raw = await asyncio.wait_for(self._owners().find_one({"_id": "primary"}), timeout=5.0)
        except Exception:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
        owner = None
        if raw is not None:
            try:
                owner = Owner.model_validate(raw)
            except ValidationError:
                try:
                    await self._workers.verify(password, _DUMMY_HASH)
                except Exception:
                    pass
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
        try:
            valid = await self._workers.verify(password, owner.password_hash if owner and owner.email == email else _DUMMY_HASH)
        except Exception:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
        if owner is None or owner.email != email or not valid:
            raise InvalidOwnerCredentials()
        if owner.session_version >= 2**63 - 1 or owner.owner_otp_generation >= 2**63 - 1:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
        return owner

    def _token(self, owner: Owner) -> tuple[str, str, datetime]:
        session_id = new_session_id()
        token = create_access_token(email=owner.email, role="owner", session_id=session_id,
                                    session_version=owner.session_version + 1, secret=self._secret,
                                    ttl_seconds=_TOKEN_SECONDS)
        claims = verify_access_token(token, secret=self._secret)
        return token, session_id, datetime.fromtimestamp(claims["exp"], timezone.utc)

    async def _transaction(self, callback: Any) -> Any:
        async def execute() -> Any:
            async with await self._db.client.start_session() as session:
                return await session.with_transaction(callback, read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern("majority"), read_preference=ReadPreference.PRIMARY,
                    max_commit_time_ms=5000)
        return await asyncio.wait_for(execute(), timeout=10.0)

    async def login(self, owner: Owner) -> str | None:
        """Return owner token or enqueue 2FA challenge and return None."""
        if not owner.email_2fa_enabled:
            token, session_id, expiry = self._token(owner)
            try:
                updated = await asyncio.wait_for(self._owners().find_one_and_update({
                    **_identity(owner), "$expr": {"$and": _types()},
                }, {"$set": {"active_session_id": session_id, "session_version": owner.session_version + 1,
                             "session_expires_at": expiry}, "$currentDate": {"session_last_activity_at": True}}, return_document=ReturnDocument.AFTER), timeout=5.0)
                if updated is None:
                    raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
                verify_access_token(token, secret=self._secret)
            except Exception:
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
            return token
        if self._queue is None:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
        otp_id = ObjectId()

        async def transition(session: Any) -> tuple[str, datetime] | None:
            updated = await self._db["owner_config"].find_one_and_update({
                **_identity(owner), "$expr": {"$and": _types() + [
                    {"$in": [{"$type": "$owner_otp_sent_at"}, ["missing", "null", "date"]]},
                    {"$lte": [{"$ifNull": ["$owner_otp_sent_at", _EPOCH]}, {"$subtract": ["$$NOW", 60000]}]},
                ]},
            }, {"$inc": {"owner_otp_generation": 1}, "$currentDate": {"owner_otp_sent_at": True}},
                return_document=ReturnDocument.AFTER, session=session)
            if updated is None:
                return None
            generation = updated.get("owner_otp_generation")
            if not isinstance(generation, int) or isinstance(generation, bool) or generation != owner.owner_otp_generation + 1:
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
            previous = await self._db["email_otps"].find({
                "email": owner.email, "purpose": "owner_2fa", "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, {"otp_hash": 1}, session=session).limit(33).to_list(length=33)
            hashes = [item.get("otp_hash") for item in previous]
            if len(hashes) > 32 or any(not isinstance(x, str) or not re.fullmatch(r"[0-9a-f]{64}", x) for x in hashes):
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
            for _ in range(16):
                otp = generate_otp()
                digest = hash_verification_value(otp, secret=self._secret, purpose="owner_2fa", subject=owner.email)
                if not any(hmac.compare_digest(digest, old) for old in hashes):
                    break
            else:
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable")
            binding = hash_verification_value(owner.password_hash, secret=self._secret,
                                               purpose="owner_2fa_binding", subject=owner.email)
            now = datetime.now(timezone.utc)
            expiry = now + timedelta(minutes=10)
            record = EmailOTP(_id=otp_id, email=owner.email, purpose="owner_2fa", owner_generation=generation,
                              owner_session_version=owner.session_version, owner_credential_binding=binding,
                              otp_hash=digest, created_at=now, expires_at=expiry)
            await self._db["email_otps"].insert_one(record.to_mongo(), session=session)
            return otp, expiry

        try:
            result = await self._transaction(transition)
            if result is not None:
                otp, expiry = result
                self._queue.submit(recipient=owner.email, template="owner_2fa_otp",
                                   values={"name": "Owner", "otp": otp, "expires_minutes": 10}, expires_at=expiry)
        except Exception:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
        return None

    async def confirm(self, owner: Owner, otp: str) -> str | None:
        if not owner.email_2fa_enabled or owner.owner_otp_generation < 1:
            return None
        token, session_id, expiry = self._token(owner)
        binding = hash_verification_value(owner.password_hash, secret=self._secret,
                                           purpose="owner_2fa_binding", subject=owner.email)

        async def transition(session: Any) -> bool:
            current = await self._db["owner_config"].find_one({
                **_identity(owner), "$expr": {"$and": _types()},
            }, session=session)
            if current is None:
                return False
            query = {"email": owner.email, "purpose": "owner_2fa", "owner_generation": owner.owner_otp_generation,
                     "owner_session_version": owner.session_version, "owner_credential_binding": binding}
            raw = await self._db["email_otps"].find_one(query, session=session)
            if raw is None:
                return False
            try:
                record = EmailOTP.model_validate(raw)
            except ValidationError:
                raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
            now = datetime.now(timezone.utc)
            if (not isinstance(record.id, ObjectId) or record.used_at is not None or record.attempts >= 5
                    or record.expires_at <= now):
                return False
            matched = verify_verification_value(otp, record.otp_hash, secret=self._secret,
                                                purpose="owner_2fa", subject=owner.email)
            update: dict[str, Any] = {"$inc": {"attempts": 1}}
            if matched:
                update["$set"] = {"used_at": now}
            changed = await self._db["email_otps"].update_one({
                **query, "_id": record.id, "used_at": None, "attempts": record.attempts,
                "$expr": {"$gt": ["$expires_at", "$$NOW"]},
            }, update, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            if not matched:
                return False
            changed = await self._db["owner_config"].update_one({
                **_identity(owner), "$expr": {"$and": _types()},
            }, {"$set": {"active_session_id": session_id, "session_version": owner.session_version + 1,
                         "session_expires_at": expiry}, "$currentDate": {"session_last_activity_at": True}}, session=session)
            if changed.matched_count != 1:
                raise _ConcurrentChange()
            return True

        try:
            success = await self._transaction(transition)
            if success:
                verify_access_token(token, secret=self._secret)
                return token
            return None
        except _ConcurrentChange:
            return None
        except Exception:
            raise OwnerLoginUnavailable("Owner login is temporarily unavailable") from None
