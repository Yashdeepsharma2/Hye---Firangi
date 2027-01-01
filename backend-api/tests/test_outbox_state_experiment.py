"""Payload-free outbox experiment; live replica checks are opt-in and disposable."""
import asyncio
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReadPreference
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from outbox_state_experiment import (COLLECTION, OutboxUnavailable, SyntheticLease, SyntheticOutbox, new_id)


class FakeCollection:
    def __init__(self):
        self.document = None
        self.exception = None
        self.acknowledged = True

    def with_options(self, **options):
        assert options["write_concern"] == WriteConcern("majority")
        return self

    async def insert_one(self, document, *, session):
        if self.exception:
            raise self.exception
        self.document = document
        return SimpleNamespace(acknowledged=self.acknowledged)

    async def find_one_and_update(self, *args, **kwargs):
        if self.exception:
            raise self.exception
        return None


class FakeDB:
    def __init__(self):
        self.collection = FakeCollection()

    def __getitem__(self, name):
        assert name == COLLECTION
        return self.collection


def run(coro):
    return asyncio.run(coro)


def expiry(minutes=5):
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


def test_payload_free_intent_requires_explicit_transaction_and_valid_inputs():
    async def scenario():
        db = FakeDB()
        store = SyntheticOutbox(db)
        intent_id = new_id()
        for bad_session in (None, SimpleNamespace(in_transaction=False)):
            with pytest.raises(ValueError):
                await store.enqueue(intent_id, expiry(), session=bad_session)
        for bad_id in ("user@example.invalid", "", str(uuid.uuid1())):
            with pytest.raises(ValueError):
                await store.enqueue(bad_id, expiry(), session=SimpleNamespace(in_transaction=True))
        with pytest.raises(ValueError):
            await store.enqueue(intent_id, datetime.now(), session=SimpleNamespace(in_transaction=True))
        await store.enqueue(intent_id, expiry(), session=SimpleNamespace(in_transaction=True))
        assert set(db.collection.document) == {"_id", "state", "expires_at"}
        assert db.collection.document["state"] == "pending"
        assert "send" not in dir(store) and "email" not in repr(db.collection.document)
        lease = SyntheticLease(intent_id, new_id())
        assert intent_id not in repr(lease) and lease.token not in repr(lease)
    run(scenario())


def test_invalid_inputs_and_database_errors_fail_closed_without_details():
    async def scenario():
        db, private = FakeDB(), "synthetic-private-driver-error"
        store = SyntheticOutbox(db)
        for lease_seconds in (0, 61, True, 2.5):
            with pytest.raises(ValueError):
                await store.claim(new_id(), lease_seconds=lease_seconds)
        with pytest.raises(ValueError):
            await store.begin(SyntheticLease(new_id(), "not-a-uuid"))
        for bad_outcome in ("retry", [], None):
            with pytest.raises(ValueError):
                await store.finish(SyntheticLease(new_id(), new_id()), bad_outcome)
        db.collection.acknowledged = False
        with pytest.raises(OutboxUnavailable):
            await store.enqueue(new_id(), expiry(), session=SimpleNamespace(in_transaction=True))
        db.collection.acknowledged = True
        db.collection.exception = RuntimeError(private)
        with pytest.raises(OutboxUnavailable) as error:
            await store.claim(new_id())
        assert private not in str(error.value)
        with pytest.raises(OutboxUnavailable):
            await store.enqueue(new_id(), expiry(), session=SimpleNamespace(in_transaction=True))
        db.collection.exception = asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):
            await store.claim(new_id())
    run(scenario())


def test_experiment_is_not_imported_by_application_source():
    app = Path(__file__).resolve().parents[1] / "app"
    for path in app.rglob("*.py"):
        assert "outbox_state_experiment" not in path.read_text(encoding="utf-8")


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
def test_replica_transaction_atomicity_claim_fencing_and_unknown_terminal_state():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_outbox_state_" + uuid.uuid4().hex]
        outbox = SyntheticOutbox(db)
        async def transaction(session, intent):
            await db.synthetic_business.insert_one({"_id": intent}, session=session)
            await outbox.enqueue(intent, expiry(), session=session)
        try:
            await db.create_collection("synthetic_business")
            await db.create_collection(COLLECTION)
            aborted, committed = new_id(), new_id()
            async with await client.start_session() as session:
                session.start_transaction(read_concern=ReadConcern("snapshot"),
                                          write_concern=WriteConcern("majority"),
                                          read_preference=ReadPreference.PRIMARY)
                await transaction(session, aborted)
                await session.abort_transaction()
            assert await db.synthetic_business.find_one({"_id": aborted}) is None
            assert await db[COLLECTION].find_one({"_id": aborted}) is None
            async with await client.start_session() as session:
                await session.with_transaction(lambda s: transaction(s, committed),
                    read_concern=ReadConcern("snapshot"), write_concern=WriteConcern("majority"),
                    read_preference=ReadPreference.PRIMARY)
            assert await db.synthetic_business.find_one({"_id": committed}) is not None
            stored = await db[COLLECTION].find_one({"_id": committed})
            assert set(stored) == {"_id", "state", "expires_at"}
            claims = await asyncio.gather(*(outbox.claim(committed) for _ in range(12)))
            leases = [item for item in claims if item is not None]
            assert len(leases) == 1
            old_lease = leases[0]
            # Force expiry only in isolated test data, no sleep or production writes.
            await db[COLLECTION].with_options(write_concern=WriteConcern("majority")).update_one(
                {"_id": committed}, {"$set": {"lease_until": datetime.now(timezone.utc) - timedelta(seconds=1)}})
            replacement = await outbox.claim(committed)
            assert replacement is not None and replacement.token != old_lease.token
            assert not await outbox.begin(old_lease)
            begins = await asyncio.gather(*(outbox.begin(replacement) for _ in range(12)))
            assert begins.count(True) == 1
            # A sending record is never automatically re-claimed after a crash.
            assert await outbox.claim(committed) is None
            assert not await outbox.finish(old_lease, "accepted")
            finishes = await asyncio.gather(*(outbox.finish(replacement, "unknown") for _ in range(12)))
            assert finishes.count(True) == 1
            assert not await outbox.finish(replacement, "accepted")
            assert await outbox.claim(committed) is None
            assert (await db[COLLECTION].find_one({"_id": committed}))["state"] == "unknown"
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    run(scenario())


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
def test_replica_rejects_expired_far_future_and_malformed_records():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_outbox_guard_" + uuid.uuid4().hex]
        outbox = SyntheticOutbox(db)
        try:
            for fields in ({"state": "pending", "expires_at": expiry(-1)},
                           {"state": "pending", "expires_at": expiry(20)},
                           {"state": ["pending"], "expires_at": expiry()},
                           {"state": "pending", "expires_at": [expiry()]},
                           {"state": "pending", "expires_at": expiry(), "claim_token": new_id()},
                           {"state": "pending", "expires_at": expiry(), "lease_until": expiry(-1)},
                           {"state": "claimed", "expires_at": expiry(), "lease_until": expiry(-1)},
                           {"state": "claimed", "expires_at": expiry(), "lease_until": expiry(-1), "claim_token": "invalid"},
                           {"state": "claimed", "expires_at": expiry(), "lease_until": expiry(-1), "claim_token": [new_id()]},
                           {"state": "claimed", "expires_at": expiry(), "lease_until": [expiry(-1)], "claim_token": new_id()}):
                intent = new_id()
                await db[COLLECTION].insert_one({"_id": intent, **fields})
                assert await outbox.claim(intent) is None
            intent, token = new_id(), new_id()
            await db[COLLECTION].insert_one({"_id": intent, "state": "claimed", "expires_at": expiry(),
                                            "lease_until": expiry(), "claim_token": [token]})
            assert not await outbox.begin(SyntheticLease(intent, token))
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    run(scenario())


class LostReplyCollection:
    """Test wrapper: apply one real Mongo update, then lose its response."""
    def __init__(self, collection):
        self.collection = collection

    def with_options(self, **options):
        return LostReplyCollection(self.collection.with_options(**options))

    async def find_one_and_update(self, *args, **kwargs):
        await self.collection.find_one_and_update(*args, **kwargs)
        raise TimeoutError("synthetic lost response")


class LostReplyDatabase:
    def __init__(self, db):
        self.db = db

    def __getitem__(self, name):
        assert name == COLLECTION
        return LostReplyCollection(self.db[name])


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
def test_replica_applied_begin_with_lost_response_does_not_reclaim():
    async def scenario():
        client = AsyncIOMotorClient(os.environ["MONGO_REPLICA_TEST_URI"], tz_aware=True,
                                    serverSelectionTimeoutMS=5000)
        db = client["firangi_outbox_unknown_" + uuid.uuid4().hex]
        outbox = SyntheticOutbox(db)
        try:
            await db.create_collection(COLLECTION)
            intent = new_id()
            async with await client.start_session() as session:
                await session.with_transaction(lambda s: outbox.enqueue(intent, expiry(), session=s),
                    read_concern=ReadConcern("snapshot"), write_concern=WriteConcern("majority"),
                    read_preference=ReadPreference.PRIMARY)
            lease = await outbox.claim(intent)
            assert lease is not None
            with pytest.raises(OutboxUnavailable) as error:
                await SyntheticOutbox(LostReplyDatabase(db)).begin(lease)
            assert "synthetic lost response" not in str(error.value)
            assert (await db[COLLECTION].find_one({"_id": intent}))["state"] == "sending"
            assert not await outbox.begin(lease)
            assert await outbox.claim(intent) is None
            # The final state may also commit before its reply disappears.
            with pytest.raises(OutboxUnavailable):
                await SyntheticOutbox(LostReplyDatabase(db)).finish(lease, "unknown")
            assert (await db[COLLECTION].find_one({"_id": intent}))["state"] == "unknown"
            assert await outbox.claim(intent) is None
        finally:
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    run(scenario())


def _isolated_worker_then_exit(pipe, uri, database_name, intent, begin):
    """Child fixture exits abruptly after the requested DB transition; no SMTP."""
    async def worker():
        client = AsyncIOMotorClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
        store = SyntheticOutbox(client[database_name])
        lease = await store.claim(intent, lease_seconds=30)
        if lease is None:
            raise RuntimeError("Synthetic claim failed")
        if begin and not await store.begin(lease):
            raise RuntimeError("Synthetic begin failed")
        pipe.send(True)
        pipe.close()
        # Intentionally terminate the worker, without cleanup or a send.
        os._exit(17)
    try:
        asyncio.run(worker())
    except BaseException:
        try:
            pipe.send(False)
            pipe.close()
        finally:
            os._exit(18)


@pytest.mark.skipif(not os.getenv("MONGO_REPLICA_TEST_URI"), reason="disposable replica required")
@pytest.mark.parametrize("begin", [False, True])
def test_replica_abrupt_worker_exit_before_or_after_begin(begin):
    import multiprocessing

    async def scenario():
        uri = os.environ["MONGO_REPLICA_TEST_URI"]
        client = AsyncIOMotorClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
        db = client["firangi_outbox_worker_" + uuid.uuid4().hex]
        outbox = SyntheticOutbox(db)
        process = None
        parent = child = None
        try:
            await db.create_collection(COLLECTION)
            intent = new_id()
            async with await client.start_session() as session:
                await session.with_transaction(lambda s: outbox.enqueue(intent, expiry(), session=s),
                    read_concern=ReadConcern("snapshot"), write_concern=WriteConcern("majority"),
                    read_preference=ReadPreference.PRIMARY)
            ctx = multiprocessing.get_context("spawn")
            parent, child = ctx.Pipe(duplex=False)
            process = ctx.Process(target=_isolated_worker_then_exit,
                                  args=(child, uri, db.name, intent, begin))
            process.start()
            child.close()
            assert await asyncio.to_thread(parent.poll, 20), "synthetic worker timed out"
            assert parent.recv() is True
            await asyncio.to_thread(process.join, 10)
            assert process.exitcode == 17
            stored = await db[COLLECTION].find_one({"_id": intent})
            assert stored["state"] == ("sending" if begin else "claimed")
            if begin:
                # No resend when the pre-send transition was committed.
                assert await outbox.claim(intent) is None
            else:
                # Advance only disposable fixture data to avoid wall-clock sleep.
                await db[COLLECTION].with_options(write_concern=WriteConcern("majority")).update_one(
                    {"_id": intent}, {"$set": {"lease_until": datetime.now(timezone.utc) - timedelta(seconds=1)}})
                assert await outbox.claim(intent) is not None
        finally:
            if process is not None and process.is_alive():
                process.terminate()
                await asyncio.to_thread(process.join, 5)
            if parent is not None:
                parent.close()
            if child is not None:
                child.close()
            try:
                await client.drop_database(db.name)
            finally:
                client.close()
    run(scenario())
