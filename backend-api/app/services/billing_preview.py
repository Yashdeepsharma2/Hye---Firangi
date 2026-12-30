"""Disconnected billing prototypes. Nothing here can authorize usage or activate a plan.

Quota calculations are illustrative only. Approval/redemption transitions have no
identity, payment, persistence, email or concurrency guarantees.
"""
from dataclasses import dataclass
from enum import Enum


_MAX_COUNT = 50_000_000


def _count(value: object) -> bool:
    return type(value) is int and 0 <= value <= _MAX_COUNT


@dataclass(frozen=True)
class QuotaLimits:
    tasks: int
    input_tokens: int
    output_tokens: int
    steps_per_task: int

    def __post_init__(self) -> None:
        if not all(_count(x) for x in (self.tasks, self.input_tokens, self.output_tokens, self.steps_per_task)):
            raise ValueError("Invalid quota values")


@dataclass(frozen=True)
class QuotaUsage:
    tasks: int
    input_tokens: int | None
    output_tokens: int | None

    def __post_init__(self) -> None:
        if not _count(self.tasks) or any(x is not None and not _count(x) for x in (self.input_tokens, self.output_tokens)):
            raise ValueError("Invalid usage values")


@dataclass(frozen=True)
class QuotaEstimate:
    tasks: int
    input_tokens: int
    output_tokens: int
    steps: int

    def __post_init__(self) -> None:
        if not all(_count(x) for x in (self.tasks, self.input_tokens, self.output_tokens, self.steps)):
            raise ValueError("Invalid estimate values")


class QuotaPreviewResult(str, Enum):
    WITHIN_ESTIMATE = "within_estimate"
    WOULD_EXCEED = "would_exceed"
    UNAVAILABLE = "unavailable"


def preview_quota(limits: object, usage: object, estimate: object, *, same_period: object) -> QuotaPreviewResult:
    """Calculate only. The caller-supplied period and counts are untrusted.

    Unknown usage or period cannot be treated as zero. Never reserves resources or
    implements the owner bypass; no result is permission to call a provider.
    """
    if (type(limits) is not QuotaLimits or type(usage) is not QuotaUsage or type(estimate) is not QuotaEstimate
            or same_period is not True or usage.input_tokens is None or usage.output_tokens is None):
        return QuotaPreviewResult.UNAVAILABLE
    if (usage.tasks + estimate.tasks > limits.tasks or
            usage.input_tokens + estimate.input_tokens > limits.input_tokens or
            usage.output_tokens + estimate.output_tokens > limits.output_tokens or
            estimate.steps > limits.steps_per_task):
        return QuotaPreviewResult.WOULD_EXCEED
    return QuotaPreviewResult.WITHIN_ESTIMATE


class ToyOrderStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REDEEMED = "redeemed"


class ToyOrderEvent(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    REDEEM = "redeem"


def preview_order_transition(status: object, event: object) -> ToyOrderStatus | None:
    """A toy state diagram, not a payment, owner decision or redemption service.

    Does not check a payer, account, email, code, expiry, order, or authorization.
    Caller-supplied statuses and events are wholly untrusted.
    """
    if type(status) is not ToyOrderStatus or type(event) is not ToyOrderEvent:
        return None
    return {
        (ToyOrderStatus.PENDING, ToyOrderEvent.APPROVE): ToyOrderStatus.APPROVED,
        (ToyOrderStatus.PENDING, ToyOrderEvent.REJECT): ToyOrderStatus.REJECTED,
        (ToyOrderStatus.APPROVED, ToyOrderEvent.REDEEM): ToyOrderStatus.REDEEMED,
    }.get((status, event))
