"""Synthetic billing prototypes: no actual payments, codes or plan changes."""
from dataclasses import FrozenInstanceError
from uuid import UUID, uuid4

import pytest

from app.services.activation_token_preview import issue_preview_token, matches_preview_token
from app.services.billing_preview import (
    QuotaEstimate, QuotaLimits, QuotaPreviewResult, QuotaUsage, ToyOrderEvent,
    ToyOrderStatus, preview_order_transition, preview_quota,
)


KEY = "synthetic-preview-key-for-tests-only-0123456789"


def test_quota_estimate_and_each_limit():
    limits = QuotaLimits(2, 100, 50, 8)
    usage = QuotaUsage(1, 40, 10)
    assert preview_quota(limits, usage, QuotaEstimate(1, 60, 40, 8), same_period=True) is QuotaPreviewResult.WITHIN_ESTIMATE
    for estimate in (QuotaEstimate(2, 0, 0, 0), QuotaEstimate(0, 61, 0, 0),
                     QuotaEstimate(0, 0, 41, 0), QuotaEstimate(0, 0, 0, 9)):
        assert preview_quota(limits, usage, estimate, same_period=True) is QuotaPreviewResult.WOULD_EXCEED
    assert preview_quota(QuotaLimits(0, 0, 0, 0), QuotaUsage(0, 0, 0), QuotaEstimate(0, 0, 0, 0), same_period=True) is QuotaPreviewResult.WITHIN_ESTIMATE


def test_quota_missing_counts_or_period_is_unavailable_not_free():
    args = (QuotaLimits(3, 100, 100, 10), QuotaUsage(0, 0, 0), QuotaEstimate(1, 5, 5, 1))
    for period in (False, None, 1, "true"):
        assert preview_quota(*args, same_period=period) is QuotaPreviewResult.UNAVAILABLE
    for usage in (QuotaUsage(0, None, 0), QuotaUsage(0, 0, None), None):
        assert preview_quota(args[0], usage, args[2], same_period=True) is QuotaPreviewResult.UNAVAILABLE
    assert preview_quota(None, args[1], args[2], same_period=True) is QuotaPreviewResult.UNAVAILABLE
    assert preview_quota(args[0], args[1], None, same_period=True) is QuotaPreviewResult.UNAVAILABLE


@pytest.mark.parametrize("bad", [-1, True, 1.0, "1", 50_000_001])
def test_quota_values_are_strictly_bounded(bad):
    for constructor, values in ((QuotaLimits, (bad, 0, 0, 0)), (QuotaUsage, (0, bad, 0)),
                                (QuotaEstimate, (0, 0, 0, bad))):
        with pytest.raises(ValueError):
            constructor(*values)


def test_simulated_status_diagram_and_terminals():
    allowed = {
        (ToyOrderStatus.PENDING, ToyOrderEvent.APPROVE): ToyOrderStatus.APPROVED,
        (ToyOrderStatus.PENDING, ToyOrderEvent.REJECT): ToyOrderStatus.REJECTED,
        (ToyOrderStatus.APPROVED, ToyOrderEvent.REDEEM): ToyOrderStatus.REDEEMED,
    }
    for status in ToyOrderStatus:
        for event in ToyOrderEvent:
            assert preview_order_transition(status, event) == allowed.get((status, event))
    assert preview_order_transition("pending", ToyOrderEvent.APPROVE) is None
    assert preview_order_transition(ToyOrderStatus.PENDING, "approve") is None
    assert preview_order_transition(None, None) is None


def test_preview_token_binding_format_redaction_and_replay_limitation():
    order = uuid4()
    issued = issue_preview_token(email=" Sample@Example.com ", order_id=order, key=KEY)
    assert len(issued.token) == 43 and len(issued.digest) == 64
    assert issued.token not in repr(issued) and issued.digest not in repr(issued)
    assert matches_preview_token(issued.token, issued.digest, email="sample@example.com", order_id=order, key=KEY)
    # Matching is intentionally stateless: it is NOT a single-use consume operation.
    assert matches_preview_token(issued.token, issued.digest, email="sample@example.com", order_id=order, key=KEY)
    assert not matches_preview_token(issued.token, issued.digest, email="other@example.com", order_id=order, key=KEY)
    assert not matches_preview_token(issued.token, issued.digest, email="sample@example.com", order_id=uuid4(), key=KEY)
    assert not matches_preview_token(issued.token, issued.digest, email="sample@example.com", order_id=order, key=KEY + "x")
    assert not matches_preview_token(issued.token[:-1] + ("A" if issued.token[-1] != "A" else "B"), issued.digest,
                                     email="sample@example.com", order_id=order, key=KEY)
    with pytest.raises(FrozenInstanceError):
        issued.token = "secret"


def test_token_invalid_inputs_and_unique_random_samples():
    order = uuid4()
    samples = [issue_preview_token(email="sample@example.com", order_id=order, key=KEY) for _ in range(20)]
    assert len({x.token for x in samples}) == len(samples)
    sample = samples[0]
    for token in (None, "x" * 42, "x" * 44, "!" * 43):
        assert not matches_preview_token(token, sample.digest, email="sample@example.com", order_id=order, key=KEY)
    assert not matches_preview_token(sample.token, "bad", email="sample@example.com", order_id=order, key=KEY)
    assert not matches_preview_token(sample.token, sample.digest, email="bad", order_id=order, key=KEY)
    assert not matches_preview_token(sample.token, sample.digest, email="sample@example.com", order_id=str(order), key=KEY)
    assert not matches_preview_token(sample.token, sample.digest, email="sample@example.com", order_id=order, key="short")
    with pytest.raises(ValueError):
        issue_preview_token(email="bad", order_id=order, key=KEY)
    with pytest.raises(ValueError):
        issue_preview_token(email="sample@example.com", order_id=UUID(int=0), key=KEY)
    with pytest.raises(ValueError):
        issue_preview_token(email="sample@example.com", order_id=order, key="short")


def test_billing_preview_is_not_registered_as_a_route():
    from app.config import Settings
    from app.main import create_app

    app = create_app(Settings())
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    assert not any(path.startswith(("/billing", "/orders", "/activation")) for path in paths)
    assert "/plans" in paths  # Read-only, authenticated and disabled by default.
