"""Password login with atomic single-session acquisition; not authorization."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pydantic import SecretStr, ValidationError
from pymongo import ReadPreference, ReturnDocument
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.security import create_access_token, new_session_id, verify_access_token, verify_password
from app.models.base import PHONE_LABELS, PhoneLabel
from app.core.session_policy import USER_IDLE_MS, idle_live
from app.models.user import User

# Public, fixed dummy hash of a non-user password; used only to reduce timing
# differences when an account does not exist. Never used as an account credential.
_DUMMY_HASH = "$argon2id$v=19$m=19456,t=2,p=1$YzLBoMDentpvzCciC14nAg$UGt+Fkh6CWM2Lij3tdH8l8nwZEvz0ZNTnpNTIiccGNg"
TOKEN_LIFETIME = 3600


class LoginUnavailable(RuntimeError):
    """Login storage or worker unavailable; a write may have committed."""


class InvalidCredentials(Exception):
    """Do not distinguish missing, invalid, banned or unverified accounts."""


class SessionAlreadyActive(Exception):
    def __init__(self, *, phone_label: str, started_at_utc_hour: str | None):
        super().__init__("An active session already exists")
        self.phone_label = phone_label
        self.started_at_utc_hour = started_at_utc_hour


class PasswordVerifyPool:
    """Bound Argon2 verification work, even when callers disconnect."""

    def __init__(self, max_concurrent: int = 2):
        if max_concurrent < 1:
            raise ValueError("Invalid password worker limit")
        self._slots = asyncio.Semaphore(max_concurrent)
        self._tasks: set[asyncio.Task[bool]] = set()
        self._closed = False

    async def verify(self, password: str, password_hash: str) -> bool:
        if self._closed or self._slots.locked():
            raise LoginUnavailable("Login is temporarily unavailable")
        await self._slots.acquire()

        async def work() -> bool:
            try:
                return await asyncio.to_thread(verify_password, password, password_hash)
            finally:
                self._slots.release()

        task = asyncio.create_task(work())
        self._tasks.add(task)

        def done(completed: asyncio.Task[bool]) -> None:
            self._tasks.discard(completed)
            if not completed.cancelled():
                completed.exception()

        task.add_done_callback(done)
        return await asyncio.shield(task)

    async def close(self) -> None:
        self._closed = True
        if self._tasks:
            await asyncio.gather(*tuple(self._tasks), return_exceptions=True)


class LoginService:
    def __init__(self, db: Any, *, secret: SecretStr, hash_workers: int = 2):
        value = secret.get_secret_value()
        if len(value.encode("utf-8").strip()) < 32:
            raise ValueError("Login requires a server signing secret")
        self._db, self._secret = db, value
        self._workers = PasswordVerifyPool(hash_workers)

    async def close(self) -> None:
        await self._workers.close()

    def _users(self) -> Any:
        return self._db["users"].with_options(
            read_preference=ReadPreference.PRIMARY, read_concern=ReadConcern("majority"),
            write_concern=WriteConcern("majority"))

    async def authenticate(self, *, email: str, password: str) -> User:
        """Authenticate without creating a session; returned model is sensitive."""
        try:
            raw = await asyncio.wait_for(self._users().find_one({"email": email}), timeout=5.0)
        except Exception:
            raise LoginUnavailable("Login is temporarily unavailable") from None
        user = None
        if raw is not None:
            try:
                user = User.model_validate(raw)
            except ValidationError:
                # Still do dummy password work before failing closed on corrupt records.
                try:
                    await self._workers.verify(password, _DUMMY_HASH)
                except Exception:
                    pass
                raise LoginUnavailable("Login is temporarily unavailable") from None
        try:
            valid = await self._workers.verify(password, user.password_hash if user is not None else _DUMMY_HASH)
        except LoginUnavailable:
            raise
        except Exception:
            raise LoginUnavailable("Login is temporarily unavailable") from None
        if user is None or not valid or not user.email_verified or user.is_banned:
            raise InvalidCredentials()
        if not isinstance(user.id, ObjectId) or user.session_version >= 2**63 - 1:
            raise LoginUnavailable("Login is temporarily unavailable")
        return user

    async def login(self, *, email: str, password: str, phone_label: PhoneLabel) -> str:
        if not isinstance(phone_label, str) or phone_label not in PHONE_LABELS:
            raise LoginUnavailable("Login is temporarily unavailable")
        user = await self.authenticate(email=email, password=password)
        try:
            users = self._users()
        except Exception:
            raise LoginUnavailable("Login is temporarily unavailable") from None
        session_id, version = new_session_id(), user.session_version + 1
        token = create_access_token(email=email, role="user", session_id=session_id,
                                    session_version=version, secret=self._secret, ttl_seconds=TOKEN_LIFETIME)
        expires_at = datetime.fromtimestamp(verify_access_token(token, secret=self._secret)["exp"], tz=timezone.utc)
        identity = {"_id": user.id, "email": email, "password_hash": user.password_hash,
                    "email_verified": True, "is_banned": False}
        try:
            # Both the password hash and old version are predicates: a password
            # change or concurrent acquisition makes this compare-and-set fail.
            updated = await asyncio.wait_for(users.find_one_and_update({
                **identity, "session_version": user.session_version,
                "$or": [
                    {"active_session_id": None, "session_expires_at": None},
                    {"active_session_id": {"$type": "string"}, "session_expires_at": {"$type": "date"},
                     "$expr": {"$lte": ["$session_expires_at", "$$NOW"]}},
                    {"active_session_id": {"$type": "string"}, "session_expires_at": {"$type": "date"},
                     "$expr": {"$or": [
                         {"$in": [{"$type": "$session_last_activity_at"}, ["missing", "null"]]},
                         {"$and": [{"$eq": [{"$type": "$session_last_activity_at"}, "date"]},
                                   {"$lte": ["$session_last_activity_at", {"$subtract": ["$$NOW", USER_IDLE_MS]}]}]},
                     ]}},
                ],
            }, {"$set": {"active_session_id": session_id, "session_version": version,
                         "session_expires_at": expires_at, "session_phone_label": phone_label},
                "$currentDate": {"session_started_at": True, "session_last_activity_at": True}}, return_document=ReturnDocument.AFTER), timeout=5.0)
            if updated is not None:
                return token
            # The client may receive conflict metadata only after its password was
            # verified and the password hash still matches the current account.
            active = await asyncio.wait_for(users.find_one({
                **identity, "active_session_id": {"$type": "string"},
                "session_expires_at": {"$type": "date"},
                "$expr": {"$and": [{"$gt": ["$session_expires_at", "$$NOW"]}, *idle_live(USER_IDLE_MS)]},
            }), timeout=5.0)
        except Exception:
            # Never retry an uncertain write or expose driver exception text.
            raise LoginUnavailable("Login is temporarily unavailable") from None
        if active is None:
            # It could be a concurrent password/state change, inconsistent session
            # metadata, or an expiry boundary. Never create a replacement blindly.
            raise LoginUnavailable("Login is temporarily unavailable")
        try:
            current = User.model_validate(active)
        except ValidationError:
            raise LoginUnavailable("Login is temporarily unavailable") from None
        started = current.session_started_at
        masked = started.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:00:00Z") if started else None
        raise SessionAlreadyActive(phone_label=current.session_phone_label or "Unknown phone",
                                   started_at_utc_hour=masked)
