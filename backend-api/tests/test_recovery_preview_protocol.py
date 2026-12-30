"""Synthetic protocol tests; not live observation, stop, authorization or consent."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.services.recovery_preview import PreviewObservation as O, PreviewState as S, RecoveryPreview


def test_handoff_requires_another_observation_and_no_automatic_retry():
    preview = RecoveryPreview()
    first = preview.request_observation()
    assert first is not None
    assert preview.report_observation(first, O.FAILED) is S.WAIT_USER
    assert preview.request_observation() is None
    assert preview.finish_planning() is S.WAIT_USER
    assert preview.user_reported_continue(preview.handoff_ticket(), True) is S.NEED_OBSERVATION
    second = preview.request_observation()
    assert second != first
    assert preview.report_observation(first, O.PROGRESS) is S.NEED_OBSERVATION
    assert preview.report_observation(second, O.PROGRESS) is S.PLANNING
    assert preview.report_observation(second, O.PROGRESS) is S.PLANNING
    assert preview.finish_planning() is S.NEED_OBSERVATION


def test_one_unchanged_reobservation_then_handoff_or_stop():
    preview = RecoveryPreview(max_observations=4, max_handoffs=1)
    a = preview.request_observation()
    assert preview.report_observation(a, O.UNCHANGED) is S.NEED_OBSERVATION
    b = preview.request_observation()
    assert preview.report_observation(b, O.UNCHANGED) is S.WAIT_USER
    assert preview.user_reported_continue(preview.handoff_ticket(), True) is S.NEED_OBSERVATION
    c = preview.request_observation()
    assert preview.report_observation(c, O.OBSTRUCTED) is S.STOPPED
    assert preview.user_reported_continue(preview.handoff_ticket(), True) is S.STOPPED
    assert preview.request_observation() is None


def test_old_handoff_report_does_not_resume_new_wait():
    preview = RecoveryPreview()
    first = preview.request_observation()
    assert preview.report_observation(first, O.FAILED) is S.WAIT_USER
    old = preview.handoff_ticket()
    assert preview.user_reported_continue(old, True) is S.NEED_OBSERVATION
    second = preview.request_observation()
    assert preview.report_observation(second, O.OBSTRUCTED) is S.WAIT_USER
    current = preview.handoff_ticket()
    assert current != old
    assert preview.user_reported_continue(old, True) is S.WAIT_USER
    assert preview.user_reported_continue(current, True) is S.NEED_OBSERVATION


def test_observation_limit_and_permanent_stop():
    preview = RecoveryPreview(max_observations=1)
    token = preview.request_observation()
    assert preview.report_observation(token, O.PROGRESS) is S.PLANNING
    assert preview.finish_planning() is S.NEED_OBSERVATION
    assert preview.request_observation() is None
    assert preview.state() is S.STOPPED
    preview = RecoveryPreview()
    token = preview.request_observation()
    assert preview.stop() is S.STOPPED
    assert preview.report_observation(token, O.PROGRESS) is S.STOPPED


def test_invalid_report_and_user_rejection_fail_closed():
    preview = RecoveryPreview()
    token = preview.request_observation()
    assert preview.report_observation(True, O.PROGRESS) is S.NEED_OBSERVATION
    assert preview.report_observation(token, "progress") is S.STOPPED
    preview = RecoveryPreview()
    token = preview.request_observation()
    assert preview.report_observation(token, O.UNKNOWN) is S.WAIT_USER
    assert preview.user_reported_continue(preview.handoff_ticket(), 1) is S.STOPPED


def test_concurrent_observation_requests_have_only_one_ticket():
    preview = RecoveryPreview()
    with ThreadPoolExecutor(max_workers=8) as pool:
        tickets = list(pool.map(lambda _: preview.request_observation(), range(40)))
    assert sum(ticket is not None for ticket in tickets) == 1


@pytest.mark.parametrize("kwargs", [{"max_observations": True}, {"max_observations": 13},
                                   {"max_handoffs": -1}, {"max_handoffs": 4}])
def test_bad_limits_rejected(kwargs):
    with pytest.raises(ValueError):
        RecoveryPreview(**kwargs)
