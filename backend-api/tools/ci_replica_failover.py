"""Destructive three-node CI-only replica experiment, hard-coded to loopback.

The script initiates a replica set and steps down its primary. Run ONLY on an
isolated disposable CI runner with the three explicitly named containers from
backend-ci.yml. It accepts no URI, credentials or arbitrary database names.
"""
import asyncio
import os
import time
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from decimal import Decimal

from bson import ObjectId
from pydantic import SecretStr
from pymongo.write_concern import WriteConcern
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from pymongo.errors import AutoReconnect, PyMongoError

from app.core.security import consume_nonce, issue_nonce, hash_verification_value, verify_access_token, create_access_token, hash_password, verify_password
from app.core.active_session import ActiveSession, SessionRevoked
from app.core.owner_session import OwnerSessionGuard
from app.models.owner import Owner
from app.models.app_release import AppRelease
from app.models.integrity import IntegrityEvidence
from app.services.integrity_check import IntegrityCheckService, IntegrityRejected, IntegrityUnavailable
from app.services.owner_logout import OwnerLogoutService, OwnerLogoutUnavailable
from app.services.login import LoginService, LoginUnavailable
from app.services.password_reset import PasswordResetService, ResetUnavailable
from app.services.session_cleanup import SessionCleanup
from app.services.mail_budget import MailSendBudget
from app.services.brevo_smtp import BrevoMailer, render_message
from app.services.usage_accounting import UsageCounts, UsageStore, UsageUnavailable, PriceSchedule, make_usage_event
from app.models.email_otp import EmailOTP
from app.models.user import User
from app.services.signup_verification import SignupVerificationService, VerificationUnavailable
from app.core.rate_limiter import Policy, RateLimiter, RateLimitUnavailable, Rule

PORTS = (27117, 27118, 27119)
NODES = [f"127.0.0.1:{port}" for port in PORTS]
DIRECT = f"mongodb://{NODES[0]}/?directConnection=true"
REPLICA = f"mongodb://{','.join(NODES)}/?replicaSet=firangiFailover"


def initialize():
    # replSetInitiate requires the other members to be reachable as well as
    # the initiating member. Read-only startup probes avoid retrying an
    # initiation with an unknown outcome; they cannot guarantee peer quorum.
    deadline = time.monotonic() + 60
    for node in NODES:
        with MongoClient(f"mongodb://{node}/?directConnection=true", serverSelectionTimeoutMS=1000,
                         connectTimeoutMS=1000, socketTimeoutMS=3000) as member:
            while True:
                try:
                    member.admin.command("ping")
                    break
                except PyMongoError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Disposable replica member did not start") from None
                    time.sleep(0.5)
    with MongoClient(DIRECT, serverSelectionTimeoutMS=1000, connectTimeoutMS=1000,
                     socketTimeoutMS=3000) as client:
        # Never retry an uncertain initiation or attach to an existing set.
        client.admin.command({"replSetInitiate": {"_id": "firangiFailover", "members": [
            {"_id": index, "host": host} for index, host in enumerate(NODES)
        ]}})
    with MongoClient(REPLICA, serverSelectionTimeoutMS=2000, connectTimeoutMS=1000,
                     socketTimeoutMS=3000) as client:
        deadline = time.monotonic() + 120
        while True:
            try:
                status = client.admin.command("replSetGetStatus")
                states = [item.get("stateStr") for item in status["members"]]
                if states.count("PRIMARY") == 1 and states.count("SECONDARY") == 2:
                    break
            except PyMongoError:
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError("Three-node replica did not become healthy")
            time.sleep(1)


def step_down(primary):
    assert primary in NODES
    uri = f"mongodb://{primary}/?directConnection=true"
    with MongoClient(uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=2000,
                     socketTimeoutMS=15000) as client:
        try:
            client.admin.command({"replSetStepDown": 45, "secondaryCatchUpPeriodSecs": 10})
        except AutoReconnect:
            # A successful stepdown can close the connection before the reply.
            pass


async def wait_for_new_primary(client, old):
    deadline = asyncio.get_running_loop().time() + 100
    while asyncio.get_running_loop().time() < deadline:
        try:
            hello = await client.admin.command("hello")
            if hello.get("isWritablePrimary") and hello.get("primary") in NODES and hello["primary"] != old:
                return hello["primary"]
        except PyMongoError:
            pass
        await asyncio.sleep(0.5)
    raise RuntimeError("No different primary was elected")


class GateUsers:
    """Hold the first transactional user read while the real primary steps down."""
    def __init__(self, collection, arrived, release):
        self.collection, self.arrived, self.release = collection, arrived, release
        self.paused = False

    def __getattr__(self, name):
        return getattr(self.collection, name)

    async def find_one(self, *args, **kwargs):
        result = await self.collection.find_one(*args, **kwargs)
        if result is not None and not self.paused:
            self.paused = True
            self.arrived.set()
            await self.release.wait()
        return result


class GateDB:
    def __init__(self, db, arrived, release):
        self.db, self.client = db, db.client
        self.users = GateUsers(db["users"], arrived, release)

    def __getitem__(self, name):
        return self.users if name == "users" else self.db[name]


async def signup_fixture(db, email="synthetic@example.com"):
    code, secret = "012345", "s" * 40
    now = datetime.now(timezone.utc)
    user_id = ObjectId()
    user = User(_id=user_id, name="Synthetic", age=25, mobile="+919876543210", email=email,
                password_hash="$argon2id$v=19$exampleplaceholder", created_at=now,
                unverified_expires_at=now + timedelta(hours=24)).to_mongo()
    otp = EmailOTP(_id=ObjectId(), email=email, purpose="signup", user_id=str(user_id),
        otp_hash=hash_verification_value(code, secret=secret, purpose="signup", subject=email),
        created_at=now, expires_at=now + timedelta(minutes=10)).to_mongo()
    await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(user)
    await db.email_otps.with_options(write_concern=WriteConcern("majority")).insert_one(otp)
    return email, code, secret, user_id, otp["_id"]


class GateLoginUsers:
    def __init__(self, collection, arrived, release):
        self.collection, self.arrived, self.release = collection, arrived, release
        self.paused = False

    def with_options(self, **kwargs):
        self.collection = self.collection.with_options(**kwargs)
        return self

    def __getattr__(self, name):
        return getattr(self.collection, name)

    async def find_one_and_update(self, *args, **kwargs):
        if not self.paused:
            self.paused = True
            self.arrived.set()
            await self.release.wait()
        return await self.collection.find_one_and_update(*args, **kwargs)


class GateLoginDB:
    def __init__(self, db, arrived, release):
        self.db, self.users = db, GateLoginUsers(db["users"], arrived, release)

    def __getitem__(self, name):
        return self.users if name == "users" else self.db[name]


async def login_fixture(db, email):
    password, secret = "synthetic-only-password", "s" * 40
    user = User(_id=ObjectId(), name="Synthetic", age=25, mobile="+919876543210", email=email,
                password_hash=hash_password(password), email_verified=True).to_mongo()
    await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(user)
    return user["_id"], password, secret


async def reset_fixture(db, email):
    now = datetime.now(timezone.utc)
    old_password, new_password, code, secret = "old-test-password", "new-test-password", "123456", "s" * 40
    user = User(_id=ObjectId(), name="Synthetic", age=25, mobile="+919876543210", email=email,
                password_hash=hash_password(old_password), email_verified=True, reset_otp_generation=1,
                session_version=3, active_session_id=str(uuid.uuid4()),
                session_expires_at=now + timedelta(minutes=30), session_last_activity_at=now).to_mongo()
    otp = EmailOTP(_id=ObjectId(), email=email, purpose="password_reset", user_id=str(user["_id"]),
                   reset_generation=1, otp_hash=hash_verification_value(code, secret=secret, purpose="password_reset", subject=email),
                   created_at=now, expires_at=now + timedelta(minutes=10)).to_mongo()
    await db.users.with_options(write_concern=WriteConcern("majority")).insert_one(user)
    await db.email_otps.with_options(write_concern=WriteConcern("majority")).insert_one(otp)
    return user, otp, old_password, new_password, code, secret


async def cleanup_fixture(db):
    now = datetime.now(timezone.utc)
    records = []
    for index in range(200):
        stale = index < 180
        records.append({"_id": ObjectId(), "email": f"cleanup-{index}@example.com",
            "active_session_id": str(uuid.uuid4()), "session_version": 2,
            "session_expires_at": now + timedelta(minutes=40),
            "session_last_activity_at": now - timedelta(minutes=40) if stale else now,
            "session_started_at": now - timedelta(minutes=41), "session_phone_label": "My phone"})
    await db.users.with_options(write_concern=WriteConcern("majority")).insert_many(records)
    return records[:180], records[180:]


async def integrity_fixture(db):
    now = datetime.now(timezone.utc)
    apk, cert, dex = "a" * 64, "b" * 64, "c" * 64
    release = AppRelease(version_code=7, version_name="1.0", min_required_version=6, is_published=True,
        github_release_apk_url="https://github.com/example/project/releases/download/v1/app.apk",
        expected_apk_sha256=apk, expected_cert_sha256=cert, expected_dex_sha256=dex)
    await db.app_releases.with_options(write_concern=WriteConcern("majority")).insert_one(release.to_mongo())
    principal = ActiveSession(user_id=ObjectId(), email="integrity@example.com", session_id=str(uuid.uuid4()),
        session_version=1, session_expires_at=now + timedelta(minutes=10), token_expires_at=now + timedelta(minutes=10))
    service = IntegrityCheckService(db, None, secret=SecretStr("s" * 40), package="com.firangi.agent", cert=cert)
    def evidence(nonce):
        return IntegrityEvidence(nonce=nonce, package_name="com.firangi.agent", version_code=7,
            apk_sha256=apk, cert_sha256=cert, dex_sha256=dex, debuggable=False, debugger_detected=False,
            instrumentation_detected=False, native_available=True)
    return service, principal, evidence


async def owner_fixture(db):
    now = datetime.now(timezone.utc)
    email, secret, session_id = "owner@example.com", "s" * 40, str(uuid.uuid4())
    owner = Owner(email=email, password_hash="$argon2id$v=19$exampleplaceholder", alert_email=email,
                  is_owner=True, unlimited_quota=True, session_version=2, active_session_id=session_id,
                  session_expires_at=now + timedelta(minutes=12), session_last_activity_at=now)
    await db.owner_config.with_options(write_concern=WriteConcern("majority")).insert_one(owner.to_mongo())
    token = create_access_token(email=email, role="owner", session_id=session_id,
                                session_version=2, secret=secret, ttl_seconds=600)
    principal = await OwnerSessionGuard(db, secret=SecretStr(secret)).validate(token)
    return principal, token, secret


async def owner_attempt(db, principal):
    try:
        await OwnerLogoutService(db).logout(principal)
        return "acknowledged"
    except SessionRevoked:
        return "revoked"
    except OwnerLogoutUnavailable:
        return "unknown"


async def experiment():
    client = AsyncIOMotorClient(REPLICA, tz_aware=True, serverSelectionTimeoutMS=12000,
                                connectTimeoutMS=3000, socketTimeoutMS=15000, retryWrites=True)
    db = client["firangi_failover_test_" + uuid.uuid4().hex]
    try:
        hello = await client.admin.command("hello")
        old = hello["primary"]
        assert old in NODES
        consumed = await issue_nonce(db, ttl_seconds=300)
        assert await consume_nonce(db, consumed) is True
        untouched = await issue_nonce(db, ttl_seconds=300)
        raced = await issue_nonce(db, ttl_seconds=300)
        limiter = RateLimiter(db, secret="synthetic-test-only-secret-32-bytes-long", timeout_seconds=5,
                              policies={"login": Policy(Rule(100, 300), Rule(2, 300))})
        ip, email = "192.0.2.10", "synthetic@example.com"
        assert (await limiter.check("login", ip=ip, email=email)).allowed
        assert (await limiter.check("login", ip=ip, email=email)).allowed
        assert not (await limiter.check("login", ip=ip, email=email)).allowed
        # Exhaust a shared installation mail budget before election; fake SMTP only.
        mail_budget = MailSendBudget(db, per_hour=2, per_day=2)
        assert await mail_budget.acquire() and await mail_budget.acquire()
        fake_smtp_calls = []
        async def fake_smtp(*args, **kwargs):
            fake_smtp_calls.append(1)
            return {}, "accepted"
        mailer = BrevoMailer(username="synthetic", password="synthetic", sender="sender@example.com",
                             budget=mail_budget, send=fake_smtp)
        mail_message = render_message(sender="sender@example.com", recipient="recipient@example.com",
                                      template="signup_welcome", values={"name": "Synthetic"})
        # Disconnected usage prototype only: no provider request, billing, or quota.
        usage_store = UsageStore(db, timeout_seconds=5)
        def usage_event():
            return make_usage_event(request_id=uuid.uuid4(), user_id=ObjectId(), model="synthetic-model", latency_ms=12,
                counts=UsageCounts(100, 20, 5), pricing=PriceSchedule("synthetic-v1", Decimal("1.0"), Decimal("2.0")))
        previously_recorded, racing_event = usage_event(), usage_event()
        await usage_store.record(previously_recorded)
        stale_sessions, fresh_sessions = await cleanup_fixture(db)
        integrity, integrity_session, make_evidence = await integrity_fixture(db)
        integrity_consumed = await integrity.challenge(integrity_session)
        await integrity.check(integrity_session, make_evidence(integrity_consumed))
        integrity_raced = await integrity.challenge(integrity_session)
        integrity_untouched = await integrity.challenge(integrity_session)
        owner_principal, owner_token, owner_secret = await owner_fixture(db)
        email_signup, code, secret, user_id, otp_id = await signup_fixture(db)
        arrived, release = asyncio.Event(), asyncio.Event()
        verification = SignupVerificationService(GateDB(db, arrived, release), None, secret=SecretStr(secret))
        async def verify_signup():
            try:
                return await verification.verify(email=email_signup, otp=code)
            except VerificationUnavailable:
                # Unknown commit is not evidence of a failed verification.
                return None
        verification_job = asyncio.create_task(verify_signup())
        await asyncio.wait_for(arrived.wait(), 10)
        login_email = "login@example.com"
        login_id, password, login_secret = await login_fixture(db, login_email)
        login_arrived, login_release = asyncio.Event(), asyncio.Event()
        login_service = LoginService(GateLoginDB(db, login_arrived, login_release), secret=SecretStr(login_secret))
        async def login_during_failover():
            try:
                return await login_service.login(email=login_email, password=password, phone_label="My phone")
            except LoginUnavailable:
                return None  # Unknown is never interpreted as non-commit.
        login_job = asyncio.create_task(login_during_failover())
        await asyncio.wait_for(login_arrived.wait(), 10)
        reset_user, reset_otp, old_password, new_password, reset_code, reset_secret = await reset_fixture(db, "reset@example.com")
        reset_arrived, reset_release = asyncio.Event(), asyncio.Event()
        reset_service = PasswordResetService(GateDB(db, reset_arrived, reset_release), None, secret=SecretStr(reset_secret))
        async def reset_during_failover():
            try:
                return await reset_service.confirm(email="reset@example.com", otp=reset_code, new_password=new_password)
            except ResetUnavailable:
                return None  # Unknown transaction outcome, not a failed reset.
        reset_job = asyncio.create_task(reset_during_failover())
        await asyncio.wait_for(reset_arrived.wait(), 10)
        barrier = asyncio.Event()
        async def contender():
            await barrier.wait()
            try:
                return await asyncio.wait_for(consume_nonce(db, raced), timeout=25)
            except (PyMongoError, asyncio.TimeoutError):
                # Unknown outcome: never count an error as non-consumption.
                return None
        async def limiter_contender():
            await barrier.wait()
            try:
                return (await limiter.check("login", ip=ip, email=email)).allowed
            except RateLimitUnavailable:
                # Unknown write or election outage must not allow a request.
                return None
        jobs = [asyncio.create_task(contender()) for _ in range(30)]
        limit_jobs = [asyncio.create_task(limiter_contender()) for _ in range(12)]
        async def owner_contender():
            await barrier.wait()
            return await owner_attempt(db, owner_principal)
        owner_jobs = [asyncio.create_task(owner_contender()) for _ in range(10)]
        async def integrity_contender():
            await barrier.wait()
            try:
                await integrity.check(integrity_session, make_evidence(integrity_raced))
                return "accepted"
            except IntegrityRejected:
                return "rejected"
            except IntegrityUnavailable:
                return "unknown"
        integrity_jobs = [asyncio.create_task(integrity_contender()) for _ in range(6)]
        async def cleanup_contender():
            await barrier.wait()
            try:
                await SessionCleanup(db, batch_size=25).run_once()
                return "complete"
            except (PyMongoError, asyncio.TimeoutError):
                return "unknown"  # May have committed a prefix of the batch.
        cleanup_jobs = [asyncio.create_task(cleanup_contender()) for _ in range(4)]
        async def usage_contender():
            await barrier.wait()
            try:
                await usage_store.record(racing_event)
                return "acknowledged"
            except UsageUnavailable:
                return "unknown"  # May have committed; do not treat this as a failure.
        usage_jobs = [asyncio.create_task(usage_contender()) for _ in range(8)]
        async def mail_contender():
            await barrier.wait()
            return await mailer.send_once(mail_message, "recipient@example.com", 10)
        mail_jobs = [asyncio.create_task(mail_contender()) for _ in range(8)]
        transition = asyncio.create_task(asyncio.to_thread(step_down, old))
        barrier.set()
        await asyncio.wait_for(transition, 40)
        results = await asyncio.wait_for(asyncio.gather(*jobs), 40)
        limit_results = await asyncio.wait_for(asyncio.gather(*limit_jobs), 40)
        owner_results = await asyncio.wait_for(asyncio.gather(*owner_jobs), 40)
        integrity_results = await asyncio.wait_for(asyncio.gather(*integrity_jobs), 40)
        cleanup_results = await asyncio.wait_for(asyncio.gather(*cleanup_jobs), 40)
        usage_results = await asyncio.wait_for(asyncio.gather(*usage_jobs), 40)
        mail_results = await asyncio.wait_for(asyncio.gather(*mail_jobs), 20)
        assert all(result == "failed" for result in mail_results) and not fake_smtp_calls
        assert all(item in ("acknowledged", "unknown") for item in usage_results)
        assert all(item in ("complete", "unknown") for item in cleanup_results)
        new = await wait_for_new_primary(client, old)
        assert new != old
        # Previously acknowledged budget consumption survives this planned election.
        assert await mailer.send_once(mail_message, "recipient@example.com", 10) == "failed"
        assert not fake_smtp_calls
        release.set()
        login_release.set()
        reset_release.set()
        token = await asyncio.wait_for(verification_job, 20)
        try:
            login_token = await asyncio.wait_for(login_job, 15)
        finally:
            await login_service.close()
        saved_login = await db.users.find_one({"_id": login_id})
        assert saved_login["session_version"] in (0, 1)
        if saved_login["session_version"] == 0:
            assert saved_login["active_session_id"] is None and login_token is None
        else:
            assert saved_login["active_session_id"] is not None
        if login_token is not None:
            assert saved_login["active_session_id"] == verify_access_token(login_token, secret=login_secret)["session_id"]
        # Independently authenticate a different account after election; no retry
        # of the earlier unknown write is performed.
        next_id, next_password, next_secret = await login_fixture(db, "after-login@example.com")
        after_login = LoginService(db, secret=SecretStr(next_secret))
        try:
            next_token = await after_login.login(email="after-login@example.com", password=next_password, phone_label="My phone")
            assert (await db.users.find_one({"_id": next_id}))["active_session_id"] == verify_access_token(next_token, secret=next_secret)["session_id"]
        finally:
            await after_login.close()
        try:
            reset_result = await asyncio.wait_for(reset_job, 20)
        finally:
            await reset_service.close()
        # Observe the reset and OTP in one snapshot: an error is not proof of
        # non-commit, and the old token/password must match whichever state won.
        async with await client.start_session() as session:
            async with session.start_transaction():
                reset_saved = await db.users.find_one({"_id": reset_user["_id"]}, session=session)
                reset_code_saved = await db.email_otps.find_one({"_id": reset_otp["_id"]}, session=session)
        if reset_saved["session_version"] == 4:
            assert reset_saved["active_session_id"] is None and reset_code_saved["used_at"] is not None
            assert verify_password(new_password, reset_saved["password_hash"])
            assert not verify_password(old_password, reset_saved["password_hash"])
        else:
            assert reset_saved["session_version"] == 3 and reset_result is not True
            assert reset_saved["active_session_id"] == reset_user["active_session_id"]
            assert reset_code_saved["used_at"] is None and verify_password(old_password, reset_saved["password_hash"])
        if reset_result is True:
            assert reset_saved["session_version"] == 4
        # New account after election, rather than a blind replay of uncertain work.
        new_user, new_otp, _, new_pw, new_code, new_secret = await reset_fixture(db, "after-reset@example.com")
        after_reset = PasswordResetService(db, None, secret=SecretStr(new_secret))
        try:
            assert await after_reset.confirm(email="after-reset@example.com", otp=new_code, new_password=new_pw) is True
            assert await after_reset.confirm(email="after-reset@example.com", otp=new_code, new_password=new_pw) is False
            final = await db.users.find_one({"_id": new_user["_id"]})
            assert final["active_session_id"] is None and final["session_version"] == 4
            assert (await db.email_otps.find_one({"_id": new_otp["_id"]}))["used_at"] is not None
        finally:
            await after_reset.close()
        # Read both documents from one snapshot; never infer non-commit from a
        # transport error. If a token returned, the matching committed state must exist.
        async with await client.start_session() as session:
            async with session.start_transaction():
                saved_user = await db.users.find_one({"_id": user_id}, session=session)
                saved_otp = await db.email_otps.find_one({"_id": otp_id}, session=session)
        assert saved_user is not None and saved_otp is not None
        if saved_user["email_verified"]:
            assert saved_user["session_version"] == 1 and saved_user["active_session_id"]
            assert saved_otp["used_at"] is not None and saved_otp["attempts"] == 1
            assert await SignupVerificationService(db, None, secret=SecretStr(secret)).verify(email=email_signup, otp=code) is None
        else:
            assert saved_user["session_version"] == 0 and saved_user["active_session_id"] is None
            assert saved_otp["used_at"] is None and saved_otp["attempts"] == 0
            assert token is None
        if token is not None:
            claims = verify_access_token(token, secret=secret)
            assert saved_user["email_verified"] and saved_user["active_session_id"] == claims["session_id"]
        # Verify a separate new account on the elected primary. This is not a
        # retry of the uncertain in-flight transaction or a recovery UX test.
        after_email, after_code, after_secret, after_user, after_otp = await signup_fixture(db, "after@example.com")
        after_service = SignupVerificationService(db, None, secret=SecretStr(after_secret))
        after_token = await after_service.verify(email=after_email, otp=after_code)
        assert after_token is not None
        after_claims = verify_access_token(after_token, secret=after_secret)
        after_saved = await db.users.find_one({"_id": after_user})
        assert after_saved["email_verified"] and after_saved["active_session_id"] == after_claims["session_id"]
        assert (await db.email_otps.find_one({"_id": after_otp}))["used_at"] is not None
        assert await after_service.verify(email=after_email, otp=after_code) is None
        assert await consume_nonce(db, consumed) is False  # majority-acknowledged before election
        assert await consume_nonce(db, untouched) is True
        assert await consume_nonce(db, untouched) is False
        # Unknown results can have committed. At most one observed winner across
        # the race and a later check, without claiming how unknown calls resolved.
        later = await consume_nonce(db, raced)
        assert sum(result is True for result in results) + int(later) <= 1
        assert await consume_nonce(db, raced) is False
        # Identical immutable event reconciliation is safe for this prototype only
        # while its document exists; never infer that an unknown write failed.
        assert await db.agent_usage.find_one({"_id": str(previously_recorded.request_id)}) == previously_recorded.document()
        await usage_store.record(previously_recorded)
        await usage_store.record(racing_event)
        assert await db.agent_usage.find_one({"_id": str(racing_event.request_id)}) == racing_event.document()
        try:
            await usage_store.record(replace(racing_event, latency_ms=racing_event.latency_ms + 1))
            raise AssertionError("Conflicting usage duplicate was accepted")
        except UsageUnavailable:
            pass
        after_usage = usage_event()
        await usage_store.record(after_usage)
        assert await db.agent_usage.count_documents({}) == 3
        # Subsequent bounded passes are the regular worker schedule, not a claim
        # that an earlier interrupted write did not commit. Check every record.
        for _ in range(3):
            await asyncio.wait_for(asyncio.gather(*(SessionCleanup(db, batch_size=25).run_once()
                                                   for _ in range(4))), 40)
        for original in stale_sessions:
            saved = await db.users.find_one({"_id": original["_id"]})
            assert saved["active_session_id"] is None and saved["session_version"] == 3
        for original in fresh_sessions:
            saved = await db.users.find_one({"_id": original["_id"]})
            assert saved["active_session_id"] == original["active_session_id"] and saved["session_version"] == 2
        try:
            await integrity.check(integrity_session, make_evidence(integrity_consumed))
            raise AssertionError("Already-consumed integrity challenge was accepted")
        except IntegrityRejected:
            pass
        await integrity.check(integrity_session, make_evidence(integrity_untouched))
        try:
            await integrity.check(integrity_session, make_evidence(integrity_raced))
            integrity_later = 1
        except IntegrityRejected:
            integrity_later = 0
        assert integrity_results.count("accepted") + integrity_later <= 1
        # Matching metadata is a self-report, not attestation or authorization.
        stored_owner = await db.owner_config.find_one({"_id": "primary"})
        assert stored_owner["is_owner"] is True
        assert owner_results.count("acknowledged") <= 1
        if stored_owner["active_session_id"] is None:
            assert stored_owner["session_version"] == owner_principal.session_version + 1
            try:
                await OwnerSessionGuard(db, secret=SecretStr(owner_secret)).validate(owner_token)
                raise AssertionError("Revoked owner token was accepted")
            except SessionRevoked:
                pass
        else:
            assert stored_owner["active_session_id"] == owner_principal.session_id
            assert stored_owner["session_version"] == owner_principal.session_version
            assert "acknowledged" not in owner_results
        # An unavailable result is not blindly retried, regardless of later state.
        assert not any(result is True for result in limit_results)
        blocked = await limiter.check("login", ip=ip, email=email)
        assert not blocked.allowed and blocked.retry_after > 0
        assert (await limiter.check("login", ip=ip, email="other@example.com")).allowed
        # Independent healthy-primary race: exactly one CAS may report success.
        race_db = client["firangi_owner_race_" + uuid.uuid4().hex]
        try:
            principal, _, _ = await owner_fixture(race_db)
            outcomes = await asyncio.gather(*(owner_attempt(race_db, principal) for _ in range(10)))
            assert outcomes.count("acknowledged") == 1
            assert outcomes.count("revoked") == 9
            saved = await race_db.owner_config.find_one({"_id": "primary"})
            assert saved["active_session_id"] is None and saved["session_version"] == principal.session_version + 1
        finally:
            await client.drop_database(race_db.name)
        print("Nonce, integrity, limiter, mail budget, cleanup, usage and auth checks passed a planned primary stepdown")
    finally:
        try:
            await client.drop_database(db.name)
        finally:
            client.close()


def main():
    if os.environ.get("FIRANGI_DISPOSABLE_FAILOVER_CI") != "1":
        raise SystemExit("This destructive test only runs on its isolated disposable CI runner")
    try:
        initialize()
        asyncio.run(experiment())
    except Exception as exc:
        # Annotate only exception class and this script's location; no secrets,
        # database documents, raw exceptions or generated test values.
        frames = [frame for frame in traceback.extract_tb(exc.__traceback__) if frame.filename.endswith("ci_replica_failover.py")]
        line = frames[-1].lineno if frames else 1
        print(f"::error title=Failover experiment::At line {line}: {type(exc).__name__}", flush=True)
        raise


if __name__ == "__main__":
    main()
