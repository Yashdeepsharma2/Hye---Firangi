"""Local primitive tests, not session verification or distributed revocation."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from bson import ObjectId
import pytest

from app.services.context_memory import ContextMemory, ContextUnavailable
from test_integrity_gate import principal


def test_stale_withdrawal_cannot_delete_replacement_task():
    memory, user = ContextMemory(), principal()
    old = memory.begin(user, "old task", consent=True)
    new = memory.begin(user, "new task", consent=True)
    assert not memory.withdraw_task(user, old)
    assert memory.snapshot(user, new).task == "new task"
    assert memory.withdraw_task(user, new)
    assert not memory.withdraw_task(user, new)
    with pytest.raises(ContextUnavailable):
        memory.snapshot(user, new)


def test_user_cleanup_is_local_and_isolates_other_users():
    memory, first = ContextMemory(), principal()
    second_session = replace(first, session_id=str(uuid4()))
    other = replace(first, user_id=ObjectId(), session_id=str(uuid4()))
    first_id = memory.begin(first, "first", consent=True)
    second_id = memory.begin(second_session, "second", consent=True)
    other_id = memory.begin(other, "other", consent=True)
    assert memory.clear_user_local(first.user_id) == 2
    assert memory.clear_user_local(first.user_id) == 0
    for session, task in [(first, first_id), (second_session, second_id)]:
        with pytest.raises(ContextUnavailable): memory.snapshot(session, task)
    assert memory.snapshot(other, other_id).task == "other"
    with pytest.raises(ContextUnavailable): memory.clear_user_local(str(first.user_id))


def test_concurrent_withdrawal_deletes_once():
    memory, user = ContextMemory(), principal()
    task = memory.begin(user, "task", consent=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: memory.withdraw_task(user, task), range(30)))
    assert results.count(True) == 1


@pytest.mark.parametrize("text", ["x\u0000y", "x\u0085y", "\ud800", "a\u202eb", "a\u200fb"])
def test_unsafe_context_text_rejected_without_echo(text):
    memory, user = ContextMemory(), principal()
    with pytest.raises(ContextUnavailable) as error:
        memory.begin(user, text, consent=True)
    assert text not in str(error.value)
    task = memory.begin(user, "valid", consent=True)
    with pytest.raises(ContextUnavailable): memory.append(user, task, "user", text)


def test_context_accepts_multilingual_text_and_valid_joiners():
    memory, user = ContextMemory(), principal()
    task = memory.begin(user, "नमस्ते 👋", consent=True)
    memory.append(user, task, "user", "जुड़ा\u200d शब्द\nठीक")
    assert memory.snapshot(user, task).history[0].text == "जुड़ा\u200d शब्द\nठीक"


def test_explicit_expiry_purges_only_expired_local_entries():
    wall = [datetime.now(timezone.utc)]
    mono = [20.0]
    memory = ContextMemory(clock=lambda: mono[0], wall_clock=lambda: wall[0], ttl_seconds=10)
    first = replace(principal(), token_expires_at=wall[0] + timedelta(seconds=100),
                    session_expires_at=wall[0] + timedelta(seconds=100))
    other = replace(first, user_id=ObjectId(), session_id=str(uuid4()))
    task = memory.begin(first, "first", consent=True)
    mono[0] += 5
    other_task = memory.begin(other, "second", consent=True)
    mono[0] += 5
    assert memory.expire_local() == 1
    assert memory.expire_local() == 0
    with pytest.raises(ContextUnavailable): memory.snapshot(first, task)
    assert memory.snapshot(other, other_task).task == "second"
