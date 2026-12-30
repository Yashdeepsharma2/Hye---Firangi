"""Synthetic amounts only. No ledger, revenue, orders or owner authorization."""
from dataclasses import dataclass
from enum import Enum


class ExampleStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REDEEMED = "redeemed"


@dataclass(frozen=True)
class ExampleRow:
    """Fake status/amount only. No buyer, UTR, identifiers or dates."""
    status: ExampleStatus
    amount_paise: int

    def __post_init__(self) -> None:
        if type(self.status) is not ExampleStatus or type(self.amount_paise) is not int or not 0 <= self.amount_paise <= 10_000_000:
            raise ValueError("Invalid synthetic row")


@dataclass(frozen=True)
class ExampleSummary:
    pending_count: int
    approved_count: int
    rejected_count: int
    redeemed_count: int
    approved_amount_paise: int
    less_supplied_cost_paise: int | None


def summarize_examples(rows: object, *, supplied_cost_paise: object) -> ExampleSummary | None:
    """Bounded arithmetic only; approved status is not proof of payment.

    Missing costs stay unknown; amounts and any difference are not revenue or net
    profit. Caller must never provide actual personal or transaction information.
    """
    if (type(rows) is not tuple or len(rows) > 1000 or any(type(row) is not ExampleRow for row in rows)
            or (supplied_cost_paise is not None and
                (type(supplied_cost_paise) is not int or not 0 <= supplied_cost_paise <= 10_000_000_000))):
        return None
    counts = {status: 0 for status in ExampleStatus}
    approved = 0
    for row in rows:
        counts[row.status] += 1
        if row.status in (ExampleStatus.APPROVED, ExampleStatus.REDEEMED):
            approved += row.amount_paise
    return ExampleSummary(counts[ExampleStatus.PENDING], counts[ExampleStatus.APPROVED], counts[ExampleStatus.REJECTED],
                          counts[ExampleStatus.REDEEMED], approved,
                          approved - supplied_cost_paise if supplied_cost_paise is not None else None)


def filter_examples(rows: object, status: object) -> tuple[ExampleRow, ...] | None:
    if (type(rows) is not tuple or len(rows) > 1000 or type(status) is not ExampleStatus
            or any(type(row) is not ExampleRow for row in rows)):
        return None
    return tuple(row for row in rows if row.status is status)
