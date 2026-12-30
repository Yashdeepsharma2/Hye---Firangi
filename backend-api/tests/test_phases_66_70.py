"""Isolated components only; no live provider, Android device, MongoDB or agent execution."""
import asyncio
import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from bson import ObjectId
from pymongo.errors import DuplicateKeyError
import pytest

from app.services.context_memory import ContextMemory, ContextUnavailable
from app.services.planner_recovery import Advice, Observation, RecoveryBudget
from app.services.study_math import MathUnavailable, arithmetic, linear_equation, percentage, gst, emi
from app.services.usage_accounting import (PriceSchedule, UsageCounts, UsageEvent, UsageStore,
                                            UsageUnavailable, estimate_cost, make_usage_event)
from test_integrity_gate import principal


def run(coro):
    return asyncio.run(coro)


def test_context_session_isolation_consent_and_stale_tasks():
    memory = ContextMemory()
    user = principal()
    with pytest.raises(ContextUnavailable): memory.begin(user, "secret", consent=1)
    task = memory.begin(user, "task secret", consent=True)
    memory.append(user, task, "user", "private content")
    assert memory.snapshot(user, task).history[0].text == "private content"
    assert "private" not in repr(memory.snapshot(user, task))
    other = replace(user, user_id=ObjectId())
    changed_session = replace(user, session_id=str(uuid4()))
    changed_version = replace(user, session_version=user.session_version + 1)
    for wrong in (other, changed_session, changed_version):
        with pytest.raises(ContextUnavailable): memory.snapshot(wrong, task)
    next_task = memory.begin(user, "new task", consent=True)
    with pytest.raises(ContextUnavailable): memory.snapshot(user, task)
    assert memory.snapshot(user, next_task).history == ()
    expired = replace(user, token_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    with pytest.raises(ContextUnavailable): memory.snapshot(expired, next_task)
    memory.clear(expired)
    with pytest.raises(ContextUnavailable): memory.snapshot(user, next_task)


def test_context_bounds_lazy_ttl_and_clock_anomaly():
    clock = [10.0]
    memory = ContextMemory(clock=lambda: clock[0], capacity=1, ttl_seconds=10)
    user, other = principal(), replace(principal(), user_id=ObjectId())
    task = memory.begin(user, "task", consent=True)
    with pytest.raises(ContextUnavailable): memory.begin(other, "task", consent=True)
    for _ in range(20): memory.append(user, task, "user", "x" * 800)
    snap = memory.snapshot(user, task)
    assert len(snap.history) <= 12 and sum(len(turn.text) for turn in snap.history) <= 6000
    with pytest.raises(ContextUnavailable): memory.append(user, task, "system", "x")
    with pytest.raises(ContextUnavailable): memory.append(user, task, "user", "x" * 801)
    clock[0] = 19.99
    assert memory.snapshot(user, task).task == "task"
    clock[0] = 20.0
    with pytest.raises(ContextUnavailable): memory.snapshot(user, task)
    new = memory.begin(other, "new", consent=True)
    clock[0] = 19.0
    with pytest.raises(ContextUnavailable): memory.snapshot(other, new)
    clock[0] = 21.0
    with pytest.raises(ContextUnavailable): memory.snapshot(other, new)


def test_context_concurrent_appends_remain_bounded_and_immutable():
    memory, user = ContextMemory(), principal()
    task = memory.begin(user, "task", consent=True)
    def append(i): memory.append(user, task, "user", str(i) * 100)
    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(append, range(100)))
    snap = memory.snapshot(user, task)
    assert len(snap.history) <= 12 and sum(len(t.text) for t in snap.history) <= 6000
    with pytest.raises(Exception): snap.history[0].text = "changed"
    memory.clear_all()
    with pytest.raises(ContextUnavailable): memory.snapshot(user, task)


def test_recovery_waits_for_user_and_caps_work():
    budget = RecoveryBudget(max_observations=6, max_recoveries=3)
    assert budget.observe(Observation.UNCHANGED) is Advice.OBSERVE_ONCE
    assert budget.observe(Observation.UNCHANGED) is Advice.ASK_USER
    assert budget.observe(Observation.PROGRESS) is Advice.ASK_USER
    assert budget.resume_after_user(True)
    assert budget.observe(Observation.PROGRESS) is Advice.CONTINUE
    assert budget.observe(Observation.OBSTRUCTED) is Advice.ASK_USER
    assert budget.resume_after_user(False) is False
    assert budget.observe(Observation.PROGRESS) is Advice.STOP
    bad = RecoveryBudget()
    assert bad.observe("progress") is Advice.STOP
    assert bad.resume_after_user(True) is False
    bounded = RecoveryBudget(max_observations=2, max_recoveries=0)
    assert bounded.observe(Observation.PROGRESS) is Advice.CONTINUE
    assert bounded.observe(Observation.PROGRESS) is Advice.CONTINUE
    assert bounded.observe(Observation.PROGRESS) is Advice.STOP
    assert bounded.observe(Observation.PROGRESS) is Advice.STOP


@pytest.mark.parametrize("expression,answer", [("2+3*4", "14"), ("(2+3)*4", "20"), ("-1.25 / 5", "-0.25"), ("0.1+0.2", "0.3")])
def test_safe_arithmetic(expression, answer):
    result = arithmetic(expression, language="hi")
    assert result.answer == answer and result.steps and result.spoken_text.startswith("परिणाम")


@pytest.mark.parametrize("expression", ["", "a+1", "1/0", "2**100", "1//2", "__import__('os')", "1e9", "0x10", "9" * 161,
                                        "1 + 2 # injection", "1_000", "1000000000000*2", "1\n+2"])
def test_arithmetic_rejects_unsupported_or_unsafe(expression):
    with pytest.raises(MathUnavailable): arithmetic(expression)


def test_study_percent_linear_gst_and_emi():
    assert linear_equation("2", "4", "10").answer == "3"
    assert linear_equation("2", "10", "4").answer == "-3"
    assert linear_equation("0", "2", "2").answer == "All real numbers"
    assert linear_equation("0", "2", "3").answer == "No solution"
    assert percentage("25", "200").answer == "12.5%"
    with pytest.raises(MathUnavailable): percentage("1", "0")
    assert gst("1000", "18", inclusive=False).answer == "1180.00"
    result = gst("1180", "18", inclusive=True, language="hi")
    assert result.answer == "1180.00" and "1000.00" in result.steps[0] and "180.00" in result.steps[1]
    assert emi("1200", "0", 12).answer == "100.00"
    assert emi("100000", "12", 12).answer == "8884.88"
    for case in [lambda: gst("1.005", "18", inclusive=False), lambda: gst("100", "101", inclusive=False),
                 lambda: gst("100", "18", inclusive=1), lambda: emi("1", "1", True),
                 lambda: emi("0", "1", 12), lambda: emi("1", "1", 361), lambda: arithmetic("1", language="xx")]:
        with pytest.raises(MathUnavailable): case()


def test_usage_exact_cost_unknown_and_validation():
    counts = UsageCounts(1_000_000, 200_000, 100_000)
    prices = PriceSchedule("rate-1", Decimal("2.50"), Decimal("10"))
    assert estimate_cost(counts, prices) == Decimal("5.500000")
    event = make_usage_event(request_id=uuid4(), user_id=ObjectId(), model="model-one", latency_ms=42, counts=counts, pricing=prices)
    doc = event.document()
    assert doc["estimated_cost_inr"] == "5.500000" and doc["usage_status"] == "reported"
    assert doc["expires_at"] - doc["created_at"] == timedelta(days=30)
    assert all(key not in doc for key in ("email", "prompt", "output", "api_key", "task"))
    assert str(event.user_id) not in repr(event)
    unknown = make_usage_event(request_id=uuid4(), user_id=ObjectId(), model="model-one", latency_ms=5, counts=None)
    assert unknown.document()["estimated_cost_inr"] is None and unknown.document()["input_tokens"] is None
    with pytest.raises(ValueError): UsageCounts(True, 1, 0)
    with pytest.raises(ValueError): UsageCounts(0, -1, 0)
    with pytest.raises(ValueError): PriceSchedule("v1", Decimal("NaN"), Decimal(1))
    with pytest.raises(ValueError): PriceSchedule("v1", 0.1, Decimal(1))
    with pytest.raises(ValueError): PriceSchedule("v1", Decimal("1e-7"), Decimal(1))
    with pytest.raises(ValueError): make_usage_event(request_id=uuid4(), user_id=ObjectId(), model="model-one", latency_ms=5, counts=None, pricing=prices)
    with pytest.raises(ValueError): replace(event, created_at=datetime(9998, 1, 1, tzinfo=timezone.utc))


class FakeCollection:
    def __init__(self): self.documents = {}; self.options = []; self.mode = "ok"; self.calls = 0
    def with_options(self, **kwargs): self.options.append(kwargs); return self
    async def insert_one(self, document):
        self.calls += 1
        if self.mode == "failure": raise RuntimeError("private database error")
        if document["_id"] in self.documents: raise DuplicateKeyError("private duplicate")
        self.documents[document["_id"]] = copy.deepcopy(document)
        if self.mode == "uncertain": raise TimeoutError("private timeout after commit")
        return SimpleNamespace(acknowledged=True)
    async def find_one(self, query, **kwargs): return copy.deepcopy(self.documents.get(query["_id"]))


class FakeDB:
    def __init__(self): self.collection = FakeCollection()
    def __getitem__(self, key): assert key == "agent_usage"; return self.collection


def test_usage_store_idempotence_conflicts_and_uncertain_writes():
    async def scenario():
        db = FakeDB(); store = UsageStore(db)
        event = make_usage_event(request_id=uuid4(), user_id=ObjectId(), model="model-one", latency_ms=10,
                                 counts=UsageCounts(10, 2, 1))
        await store.record(event)
        await store.record(event)  # Duplicate only accepted when every stored field matches.
        assert len(db.collection.documents) == 1
        assert any(option.get("write_concern").document == {"w": "majority"} for option in db.collection.options if option.get("write_concern"))
        assert any(option.get("read_concern").level == "majority" for option in db.collection.options if option.get("read_concern"))
        with pytest.raises(UsageUnavailable): await store.record(replace(event, latency_ms=11))
        db.collection.mode = "uncertain"
        other = replace(event, request_id=uuid4())
        with pytest.raises(UsageUnavailable) as error: await store.record(other)
        assert "private" not in str(error.value)
        assert db.collection.calls == 4  # No automatic retry after uncertain write.
        db.collection.mode = "ok"
        await store.record(other)  # Reconcile using precisely the same event/id.
        assert len(db.collection.documents) == 2
    run(scenario())


def test_concurrent_duplicate_usage_event_is_recorded_once():
    async def scenario():
        db = FakeDB(); store = UsageStore(db)
        event = make_usage_event(request_id=uuid4(), user_id=ObjectId(), model="model-one", latency_ms=1,
                                 counts=UsageCounts(1, 1, 0))
        await asyncio.gather(*(store.record(event) for _ in range(20)))
        assert len(db.collection.documents) == 1
    run(scenario())


@pytest.mark.parametrize("short_field", ["token_expires_at", "session_expires_at"])
def test_context_deadline_capped_by_original_session_or_token(short_field):
    wall = [datetime.now(timezone.utc)]
    mono = [10.0]
    memory = ContextMemory(clock=lambda: mono[0], wall_clock=lambda: wall[0], ttl_seconds=900, capacity=1)
    user = replace(principal(), token_expires_at=wall[0] + timedelta(seconds=100),
                   session_expires_at=wall[0] + timedelta(seconds=100))
    user = replace(user, **{short_field: wall[0] + timedelta(seconds=5)})
    task = memory.begin(user, "sensitive", consent=True)
    # A refreshed principal with the same session cannot extend the original task.
    refreshed = replace(user, token_expires_at=wall[0] + timedelta(seconds=100),
                        session_expires_at=wall[0] + timedelta(seconds=100))
    wall[0] += timedelta(seconds=4)
    mono[0] += 4
    assert memory.snapshot(refreshed, task).task == "sensitive"
    wall[0] -= timedelta(seconds=20)  # Wall-clock rollback cannot extend monotonic retention.
    mono[0] += 1
    with pytest.raises(ContextUnavailable):
        memory.snapshot(refreshed, task)
    # Lazy purge releases capacity when a subsequent call accesses the store.
    other = replace(refreshed, user_id=ObjectId())
    assert memory.begin(other, "new", consent=True)


def test_context_wall_clock_forward_jump_expires_and_purges_task():
    wall = [datetime.now(timezone.utc)]
    mono = [0.0]
    memory = ContextMemory(clock=lambda: mono[0], wall_clock=lambda: wall[0], ttl_seconds=900)
    user = replace(principal(), token_expires_at=wall[0] + timedelta(seconds=5),
                   session_expires_at=wall[0] + timedelta(seconds=100))
    task = memory.begin(user, "sensitive", consent=True)
    refreshed = replace(user, token_expires_at=wall[0] + timedelta(seconds=100))
    wall[0] += timedelta(seconds=5)
    with pytest.raises(ContextUnavailable):
        memory.snapshot(refreshed, task)


def test_context_invalid_wall_clock_clears_store():
    wall = [datetime.now(timezone.utc)]
    memory = ContextMemory(wall_clock=lambda: wall[0])
    user = principal()
    task = memory.begin(user, "sensitive", consent=True)
    wall[0] = wall[0].replace(tzinfo=None)
    with pytest.raises(ContextUnavailable):
        memory.snapshot(user, task)
    wall[0] = datetime.now(timezone.utc)
    with pytest.raises(ContextUnavailable):
        memory.snapshot(user, task)
