"""Functional synthetic key-change tests, not a production rotation procedure."""
import asyncio
from datetime import datetime, timedelta, timezone
import os
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern

from app.core.active_session import ActiveSessionGuard
from app.core.owner_session import OwnerSessionGuard
from app.core.rate_limiter import Policy, RateLimiter, Rule
from app.core.security import (InvalidAccessToken, create_access_token, hash_verification_value,
                               verify_access_token, verify_verification_value)
from app.db.mongo import create_indexes
from app.services.login import LoginService, SessionAlreadyActive
from app.services.mail_budget import MailSendBudget
from test_login import EMAIL, PASSWORD, SECRET as OLD_KEY, user_record
from test_rate_limiter import FakeDatabase
from test_session_cleanup_guards import owner_doc, owner_token

NEW_KEY = "t" * 40  # Synthetic fixture, never a real credential.
CODE = "123456"


def test_synthetic_tokens_and_existing_pending_code_use_current_secret():
    token = create_access_token(email=EMAIL, role="user", session_id=str(uuid.uuid4()),
                                session_version=1, secret=OLD_KEY)
    assert verify_access_token(token, secret=OLD_KEY)["role"] == "user"
    with pytest.raises(InvalidAccessToken):
        verify_access_token(token, secret=NEW_KEY)
    for purpose in ("signup", "password_reset", "session_transfer", "owner_2fa"):
        digest = hash_verification_value(CODE, secret=OLD_KEY, purpose=purpose, subject=EMAIL)
        assert verify_verification_value(CODE, digest, secret=OLD_KEY, purpose=purpose, subject=EMAIL)
        assert not verify_verification_value(CODE, digest, secret=NEW_KEY, purpose=purpose, subject=EMAIL)


def test_limiter_buckets_split_but_mail_budget_uses_separate_fixed_window():
    async def scenario():
        db = FakeDatabase()
        policy = {"login": Policy(ip=Rule(1, 600), email=Rule(1, 600))}
        old = RateLimiter(db, secret=OLD_KEY, policies=policy)
        new = RateLimiter(db, secret=NEW_KEY, policies=policy)
        mail = MailSendBudget(db, per_hour=1, per_day=2)
        assert (await old.check("login", ip="192.0.2.7", email=EMAIL)).allowed
        assert not (await old.check("login", ip="192.0.2.7", email=EMAIL)).allowed
        assert await mail.acquire()
        # Different application signing secrets use separate rate-limit buckets.
        assert (await new.check("login", ip="192.0.2.7", email=EMAIL)).allowed
        assert not (await old.check("login", ip="192.0.2.7", email=EMAIL)).allowed
        # This installation's shared mail windows use fixed identifiers instead.
        assert not await mail.acquire()
    asyncio.run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
def test_disposable_replica_key_change_and_session_recovery_boundaries():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_rotation_test_" + uuid.uuid4().hex]
        old_login = new_login = None
        try:
            await create_indexes(db)
            users = db.users.with_options(write_concern=WriteConcern("majority"))
            await users.insert_one(user_record())
            old_login = LoginService(db, secret=SecretStr(OLD_KEY))
            new_login = LoginService(db, secret=SecretStr(NEW_KEY))
            old_guard = ActiveSessionGuard(db, secret=SecretStr(OLD_KEY))
            new_guard = ActiveSessionGuard(db, secret=SecretStr(NEW_KEY))
            token = await old_login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            await old_guard.validate(token)
            with pytest.raises(InvalidAccessToken):
                await new_guard.validate(token)
            # Rotation invalidates the bearer token but does not clear the active
            # session record. Fresh login can remain blocked until recovery/expiry.
            with pytest.raises(SessionAlreadyActive):
                await new_login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")

            owner = owner_doc()
            await db.owner_config.with_options(write_concern=WriteConcern("majority")).insert_one(owner)
            old_owner_guard = OwnerSessionGuard(db, secret=SecretStr(OLD_KEY))
            new_owner_guard = OwnerSessionGuard(db, secret=SecretStr(NEW_KEY))
            old_owner_token = owner_token(owner)
            await old_owner_guard.validate(old_owner_token)
            with pytest.raises(InvalidAccessToken):
                await new_owner_guard.validate(old_owner_token)

            # Advance synthetic data only: never edit a production session this way.
            await users.update_one({"email": EMAIL}, {"$set": {
                "session_expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)}})
            new_token = await new_login.login(email=EMAIL, password=PASSWORD, phone_label="My phone")
            await new_guard.validate(new_token)
            with pytest.raises(InvalidAccessToken):
                await old_guard.validate(new_token)
        finally:
            if old_login is not None:
                await old_login.close()
            if new_login is not None:
                await new_login.close()
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    asyncio.run(scenario())
