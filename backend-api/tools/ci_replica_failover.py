"""Destructive three-node CI-only replica experiment, hard-coded to loopback.

The script initiates a replica set and steps down its primary. Run ONLY on an
isolated disposable CI runner with the three explicitly named containers from
backend-ci.yml. It accepts no URI, credentials or arbitrary database names.
"""
import asyncio
import os
import time
import uuid

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from pymongo.errors import AutoReconnect, PyMongoError

from app.core.security import consume_nonce, issue_nonce
from app.core.rate_limiter import Policy, RateLimiter, RateLimitUnavailable, Rule

PORTS = (27117, 27118, 27119)
NODES = [f"127.0.0.1:{port}" for port in PORTS]
DIRECT = f"mongodb://{NODES[0]}/?directConnection=true"
REPLICA = f"mongodb://{','.join(NODES)}/?replicaSet=firangiFailover"


def initialize():
    with MongoClient(DIRECT, serverSelectionTimeoutMS=1000, connectTimeoutMS=1000,
                     socketTimeoutMS=3000) as client:
        deadline = time.monotonic() + 60
        while True:
            try:
                client.admin.command("ping")
                break
            except PyMongoError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("Disposable replica did not start") from None
                time.sleep(0.5)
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
        transition = asyncio.create_task(asyncio.to_thread(step_down, old))
        barrier.set()
        await asyncio.wait_for(transition, 40)
        results = await asyncio.wait_for(asyncio.gather(*jobs), 40)
        limit_results = await asyncio.wait_for(asyncio.gather(*limit_jobs), 40)
        new = await wait_for_new_primary(client, old)
        assert new != old
        assert await consume_nonce(db, consumed) is False  # majority-acknowledged before election
        assert await consume_nonce(db, untouched) is True
        assert await consume_nonce(db, untouched) is False
        # Unknown results can have committed. At most one observed winner across
        # the race and a later check, without claiming how unknown calls resolved.
        later = await consume_nonce(db, raced)
        assert sum(result is True for result in results) + int(later) <= 1
        assert await consume_nonce(db, raced) is False
        assert not any(result is True for result in limit_results)
        blocked = await limiter.check("login", ip=ip, email=email)
        assert not blocked.allowed and blocked.retry_after > 0
        assert (await limiter.check("login", ip=ip, email="other@example.com")).allowed
        print("Nonce and rate-limit majority-write races and planned primary stepdown passed")
    finally:
        try:
            await client.drop_database(db.name)
        finally:
            client.close()


def main():
    if os.environ.get("FIRANGI_DISPOSABLE_FAILOVER_CI") != "1":
        raise SystemExit("This destructive test only runs on its isolated disposable CI runner")
    initialize()
    asyncio.run(experiment())


if __name__ == "__main__":
    main()
