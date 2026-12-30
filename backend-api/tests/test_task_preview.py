"""Synthetic state and advice tests; no real action, file or provider calls."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.services.task_preview import (
    DocumentAdvice, Outcome, PreviewAction, RecoverySituation, Risk, RiskAdvice,
    Stage, TaskPreview, document_advice, recovery_advice, risk_advice,
)


def cycle(task, outcome=Outcome.PROGRESS):
    assert task.observed() is Stage.THINK
    assert task.proposed(PreviewAction.SCROLL) is Stage.ACT
    assert task.acted() is Stage.VERIFY
    return task.verified(outcome)


def test_happy_path_and_terminal_state():
    task = TaskPreview(2)
    assert cycle(task) is Stage.OBSERVE
    assert cycle(task, Outcome.FINISHED) is Stage.DONE
    assert task.status() == (Stage.DONE, 2)
    assert task.abort() is Stage.DONE
    assert task.observed() is Stage.DONE
    assert task.proposed(PreviewAction.SCROLL) is Stage.DONE
    assert task.acted() is Stage.DONE
    assert task.verified(Outcome.PROGRESS) is Stage.DONE


def test_step_cap_and_unchanged_loop():
    task = TaskPreview(1)
    assert cycle(task) is Stage.OBSERVE
    task.observed()
    assert task.proposed(PreviewAction.NAVIGATE) is Stage.STOPPED
    assert task.status() == (Stage.STOPPED, 1)
    looping = TaskPreview()
    assert cycle(looping, Outcome.UNCHANGED) is Stage.OBSERVE
    assert cycle(looping, Outcome.UNCHANGED) is Stage.STOPPED
    resetting = TaskPreview()
    assert cycle(resetting, Outcome.UNCHANGED) is Stage.OBSERVE
    assert cycle(resetting, Outcome.PROGRESS) is Stage.OBSERVE
    assert cycle(resetting, Outcome.UNCHANGED) is Stage.OBSERVE


def test_out_of_order_invalid_unknown_and_abort_fail_closed():
    task = TaskPreview()
    assert task.acted() is Stage.OBSERVE
    assert task.verified(Outcome.FINISHED) is Stage.OBSERVE
    assert task.proposed(PreviewAction.SCROLL) is Stage.OBSERVE
    task.observed()
    assert task.proposed("scroll") is Stage.STOPPED
    assert task.abort() is Stage.STOPPED
    task = TaskPreview()
    assert cycle(task, Outcome.UNKNOWN) is Stage.STOPPED
    task = TaskPreview()
    task.observed(); task.proposed(PreviewAction.OTHER); task.acted()
    assert task.verified("finished") is Stage.STOPPED
    task = TaskPreview()
    task.observed(); task.proposed(PreviewAction.NAVIGATE)
    assert task.abort() is Stage.STOPPED
    assert task.acted() is Stage.STOPPED


@pytest.mark.parametrize("limit", [0, 21, True, -1, 1.5, "8", None])
def test_bad_limits(limit):
    with pytest.raises(ValueError):
        TaskPreview(limit)


def test_concurrent_transition_is_counted_once():
    task = TaskPreview()
    task.observed(); task.proposed(PreviewAction.SCROLL)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: task.acted(), range(40)))
    assert set(results) == {Stage.VERIFY}
    assert task.status() == (Stage.VERIFY, 1)


def test_risk_advice_never_authorizes():
    for risk in Risk:
        expected = RiskAdvice.STOP_UNKNOWN if risk is Risk.OTHER else RiskAdvice.CONFIRM_WITH_USER
        assert risk_advice([risk]) is expected
    for invalid in ([], None, ["payment"], [Risk.PAYMENT, Risk.OTHER], [Risk.CALL] * 8, {Risk.CALL}):
        assert risk_advice(invalid) is RiskAdvice.STOP_UNKNOWN
    assert risk_advice((Risk.PAYMENT, Risk.AMBIGUOUS_RECIPIENT)) is RiskAdvice.CONFIRM_WITH_USER


def test_recovery_and_privacy_advice_are_static_and_do_not_accept_content():
    assert "do not resubmit" in recovery_advice(RecoverySituation.FORM_ERROR)
    assert "do not navigate" in recovery_advice(RecoverySituation.BROWSER_ERROR)
    assert "choose" in recovery_advice(RecoverySituation.DOWNLOAD)
    assert recovery_advice("secret") == "Stop and ask the user for help."
    assert recovery_advice(RecoverySituation.UNKNOWN) == "Stop and ask the user for help."
    assert document_advice() is DocumentAdvice.NO_DOCUMENT_CONTENT
