"""Process-local boundary regression, not a distributed-revocation test."""
import multiprocessing
import queue

import pytest

from app.services.context_memory import ContextMemory, ContextUnavailable
from test_integrity_gate import principal


def _child_worker(session, results):
    memory = ContextMemory()
    removed = memory.clear_user_local(session.user_id)
    task = memory.begin(session, "child synthetic task", consent=True)
    results.put((removed, task))


def test_spawned_worker_cannot_clear_or_read_another_workers_context():
    session = principal()
    local = ContextMemory()
    local_task = local.begin(session, "parent synthetic task", consent=True)
    process_context = multiprocessing.get_context("spawn")
    results = process_context.Queue()
    process = process_context.Process(target=_child_worker, args=(session, results))
    try:
        process.start()
        removed, child_task = results.get(timeout=15)
        process.join(timeout=15)
        assert process.exitcode == 0
        assert removed == 0
        assert local.snapshot(session, local_task).task == "parent synthetic task"
        with pytest.raises(ContextUnavailable):
            local.snapshot(session, child_task)
    except queue.Empty:
        pytest.fail("Synthetic child process did not report in time")
    finally:
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
        results.close()
        results.join_thread()
