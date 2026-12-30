"""Disconnected usage-event prototype. This is not quota enforcement or a billing ledger."""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
import re
from typing import Any
from uuid import UUID

from bson import ObjectId
from pymongo import ReadPreference
from pymongo.errors import DuplicateKeyError
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern


class UsageUnavailable(RuntimeError):
    pass


@dataclass(frozen=True, repr=False)
class UsageCounts:
    """Input, visible output and thinking tokens must be disjoint provider-reported counts."""
    input_tokens: int
    visible_output_tokens: int
    thinking_tokens: int

    def __post_init__(self) -> None:
        if any(type(value) is not int or not 0 <= value <= 50_000_000 for value in
               (self.input_tokens, self.visible_output_tokens, self.thinking_tokens)):
            raise ValueError("Invalid usage counts")


@dataclass(frozen=True, repr=False)
class PriceSchedule:
    """Explicit, externally verified indicative INR rates per million tokens."""
    version: str
    input_inr_per_million: Decimal
    output_inr_per_million: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.version, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", self.version):
            raise ValueError("Invalid pricing")
        for value in (self.input_inr_per_million, self.output_inr_per_million):
            if (not isinstance(value, Decimal) or not value.is_finite() or value < 0 or value > 1_000_000
                    or not -6 <= value.as_tuple().exponent <= 6):
                raise ValueError("Invalid pricing")


def estimate_cost(counts: UsageCounts, prices: PriceSchedule) -> Decimal:
    if type(counts) is not UsageCounts or type(prices) is not PriceSchedule:
        raise ValueError("Invalid estimate")
    try:
        with localcontext() as ctx:
            ctx.prec = 28
            output = counts.visible_output_tokens + counts.thinking_tokens
            amount = (Decimal(counts.input_tokens) * prices.input_inr_per_million +
                      Decimal(output) * prices.output_inr_per_million) / Decimal(1_000_000)
            return amount.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except DecimalException:
        raise ValueError("Invalid estimate") from None


@dataclass(frozen=True, repr=False)
class UsageEvent:
    """Create once per provider attempt and reuse the same instance after an uncertain write."""
    request_id: UUID = field(repr=False)
    user_id: ObjectId = field(repr=False)
    model: str
    latency_ms: int
    created_at: datetime
    counts: UsageCounts | None = field(repr=False)
    pricing: PriceSchedule | None = field(repr=False)

    def __post_init__(self) -> None:
        if (type(self.request_id) is not UUID or self.request_id.version != 4 or type(self.user_id) is not ObjectId
                or not isinstance(self.model, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,127}", self.model)
                or type(self.latency_ms) is not int or not 0 <= self.latency_ms <= 3_600_000
                or not isinstance(self.created_at, datetime) or self.created_at.utcoffset() != timedelta(0)
                or self.created_at.microsecond % 1000 != 0
                or (self.counts is not None and type(self.counts) is not UsageCounts)
                or (self.pricing is not None and type(self.pricing) is not PriceSchedule)
                or (self.counts is None and self.pricing is not None)):
            raise ValueError("Invalid usage event")
        now = datetime.now(timezone.utc)
        if not now - timedelta(days=30) <= self.created_at <= now + timedelta(minutes=5):
            raise ValueError("Invalid usage event")

    def document(self) -> dict[str, Any]:
        cost = estimate_cost(self.counts, self.pricing) if self.counts is not None and self.pricing is not None else None
        return {
            "_id": str(self.request_id), "user_id": self.user_id, "model": self.model,
            "latency_ms": self.latency_ms, "created_at": self.created_at,
            "expires_at": self.created_at + timedelta(days=30),
            "usage_status": "reported" if self.counts is not None else "unknown",
            "input_tokens": self.counts.input_tokens if self.counts else None,
            "visible_output_tokens": self.counts.visible_output_tokens if self.counts else None,
            "thinking_tokens": self.counts.thinking_tokens if self.counts else None,
            "price_version": self.pricing.version if self.pricing else None,
            "input_inr_per_million": str(self.pricing.input_inr_per_million) if self.pricing else None,
            "output_inr_per_million": str(self.pricing.output_inr_per_million) if self.pricing else None,
            "estimated_cost_inr": format(cost, "f") if cost is not None else None,
        }


def make_usage_event(*, request_id: UUID, user_id: ObjectId, model: str, latency_ms: int,
                     counts: UsageCounts | None, pricing: PriceSchedule | None = None) -> UsageEvent:
    now = datetime.now(timezone.utc)
    now = now.replace(microsecond=(now.microsecond // 1000) * 1000)  # BSON has millisecond precision.
    return UsageEvent(request_id, user_id, model, latency_ms, now, counts, pricing)


class UsageStore:
    """Majority writes, duplicate verification and generic failures; no blind retries."""
    def __init__(self, db: Any, *, timeout_seconds: float = 3.0):
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (float, int)) or not 0 < timeout_seconds <= 10:
            raise ValueError("Invalid timeout")
        self._db, self._timeout = db, timeout_seconds

    async def record(self, event: UsageEvent) -> None:
        if type(event) is not UsageEvent:
            raise UsageUnavailable("Usage recording unavailable")
        document = event.document()
        try:
            collection = self._db["agent_usage"].with_options(write_concern=WriteConcern("majority"))
            result = await asyncio.wait_for(collection.insert_one(document), timeout=self._timeout)
            if not result.acknowledged:
                raise UsageUnavailable("Usage recording unavailable")
        except DuplicateKeyError:
            try:
                read = self._db["agent_usage"].with_options(read_preference=ReadPreference.PRIMARY,
                                                            read_concern=ReadConcern("majority"))
                existing = await asyncio.wait_for(read.find_one({"_id": document["_id"]}, max_time_ms=2000),
                                                  timeout=self._timeout)
                if existing != document:
                    raise UsageUnavailable("Usage recording unavailable")
            except Exception:
                raise UsageUnavailable("Usage recording unavailable") from None
        except Exception:
            # A timeout or server error may have committed; caller must retain the same immutable event for reconciliation.
            raise UsageUnavailable("Usage recording unavailable") from None
