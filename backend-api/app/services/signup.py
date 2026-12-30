"""Signup initiation; verification and resend are separate services."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pydantic import SecretStr
from pymongo.errors import DuplicateKeyError

from app.core.security import generate_otp, hash_password, hash_verification_value
from app.models.auth import SignupRequest
from app.models.email_otp import EmailOTP
from app.models.user import User


class SignupUnavailable(RuntimeError):
    """Signup could not be initiated without safely completing its work."""


class PasswordHashPool:
    """Bound in-process Argon2 concurrency, including after request cancellation."""

    def __init__(self, max_concurrent: int = 2):
        if max_concurrent < 1:
            raise ValueError("Invalid password worker limit")
        self._slots = asyncio.Semaphore(max_concurrent)
        self._tasks: set[asyncio.Task[str]] = set()
        self._closed = False

    async def hash(self, password: str) -> str:
        if self._closed or self._slots.locked():
            raise SignupUnavailable("Signup is temporarily unavailable")
        await self._slots.acquire()

        async def work() -> str:
            try:
                return await asyncio.to_thread(hash_password, password)
            finally:
                self._slots.release()

        task = asyncio.create_task(work())
        self._tasks.add(task)

        def done(completed: asyncio.Task[str]) -> None:
            self._tasks.discard(completed)
            if not completed.cancelled():
                completed.exception()  # Consume exceptions even if the request disconnected.

        task.add_done_callback(done)
        # A disconnected client must not free a slot while Argon2 is still running.
        return await asyncio.shield(task)

    async def close(self) -> None:
        self._closed = True
        if self._tasks:
            await asyncio.gather(*tuple(self._tasks), return_exceptions=True)


class SignupService:
    def __init__(self, db: Any, queue: Any, *, secret: SecretStr, hash_workers: int = 2):
        value = secret.get_secret_value()
        if len(value.encode("utf-8").strip()) < 32:
            raise ValueError("Signup requires a server signing secret")
        self._db = db
        self._queue = queue
        self._secret = secret
        self._hashers = PasswordHashPool(hash_workers)

    async def close(self) -> None:
        await self._hashers.close()

    async def _cleanup(self, user_id: ObjectId, otp_id: ObjectId) -> None:
        # Best-effort compensation only for the IDs this request generated.
        # TTL indexes are a fallback if an uncertain write/cleanup is delayed.
        async def delete(collection: str, query: dict[str, Any]) -> None:
            try:
                await asyncio.wait_for(self._db[collection].delete_one(query), timeout=2.0)
            except Exception:
                pass  # Do not log driver messages or record contents.

        await delete("email_otps", {"_id": otp_id, "user_id": str(user_id)})
        await delete("users", {"_id": user_id, "email_verified": False})

    async def signup(self, data: SignupRequest) -> None:
        """Queue signup mail or return generically for an existing email.

        The two MongoDB writes are not a transaction. If a write or queue
        submission fails, compensation is best-effort; TTL cleanup is a fallback.
        A successful return means queued, not delivered or verified.
        """
        password_hash = await self._hashers.hash(data.password.get_secret_value())
        user_id, otp_id = ObjectId(), ObjectId()
        now = datetime.now(timezone.utc)
        otp = generate_otp()
        otp_expiry = now + timedelta(minutes=10)
        user = User(_id=user_id, name=data.name, age=data.age, mobile=data.mobile, email=data.email,
                    password_hash=password_hash, language_pref=data.language_pref, email_verified=False,
                    unverified_expires_at=now + timedelta(hours=24), signup_otp_sent_at=now, created_at=now)
        record = EmailOTP(_id=otp_id, email=data.email, purpose="signup", user_id=str(user_id),
                          otp_hash=hash_verification_value(otp, secret=self._secret.get_secret_value(),
                                                           purpose="signup", subject=data.email),
                          created_at=now, expires_at=otp_expiry)
        try:
            await asyncio.wait_for(self._db["users"].insert_one(user.to_mongo()), timeout=5.0)
        except DuplicateKeyError:
            # Do not modify an existing account or issue a new code on signup.
            return
        except asyncio.CancelledError:
            await asyncio.shield(self._cleanup(user_id, otp_id))
            raise
        except Exception:
            await self._cleanup(user_id, otp_id)
            raise SignupUnavailable("Signup is temporarily unavailable") from None

        try:
            await asyncio.wait_for(self._db["email_otps"].insert_one(record.to_mongo()), timeout=5.0)
            self._queue.submit(recipient=data.email, template="signup_otp",
                               values={"name": data.name, "otp": otp, "expires_minutes": 10},
                               expires_at=otp_expiry)
        except asyncio.CancelledError:
            await asyncio.shield(self._cleanup(user_id, otp_id))
            raise
        except Exception:
            await self._cleanup(user_id, otp_id)
            raise SignupUnavailable("Signup is temporarily unavailable") from None
