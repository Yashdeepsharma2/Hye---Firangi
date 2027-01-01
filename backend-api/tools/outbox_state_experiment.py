"""Synthetic, payload-free Mongo outbox state experiment.

This module is excluded from the runtime image and is NOT wired to auth, a
worker, keys, email addresses, OTPs or SMTP. It MUST NOT be used for delivery.
The caller must treat all timeouts/cancellations as unknown database outcomes.
"""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid

from pymongo import ReturnDocument
from pymongo.write_concern import WriteConcern

COLLECTION = "mail_outbox_prototype"
MAX_LIFETIME_MS = 600_000
OPERATION_TIMEOUT_SECONDS = 3.0
_UUID4_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"


class OutboxUnavailable(RuntimeError):
    """A database operation failed or has an unknown outcome."""


@dataclass(frozen=True, repr=False)
class SyntheticLease:
    intent_id: str = field(repr=False)
    token: str = field(repr=False)


def new_id() -> str:
    return str(uuid.uuid4())


def _valid_id(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
        return parsed.version == 4 and str(parsed) == value
    except ValueError:
        return False


def _live_expiry() -> list[dict[str, Any]]:
    # Server time is authoritative for eligibility; TTL is never relied on.
    return [
        {"$eq": [{"$type": "$expires_at"}, "date"]},
        {"$gt": ["$expires_at", "$$NOW"]},
        {"$lte": ["$expires_at", {"$add": ["$$NOW", MAX_LIFETIME_MS]}]},
    ]


def _typed_equals(field: str, expected: str) -> list[dict[str, Any]]:
    return [{"$eq": [{"$type": "$" + field}, "string"]},
            {"$eq": ["$" + field, {"$literal": expected}]}]


def _valid_token_expr() -> dict[str, Any]:
    # $cond avoids calling $regexMatch on malformed non-string fields.
    return {"$cond": [
        {"$eq": [{"$type": "$claim_token"}, "string"]},
        {"$regexMatch": {"input": "$claim_token", "regex": _UUID4_PATTERN}},
        False,
    ]}


class SyntheticOutbox:
    """Explicit-ID atomic transitions only; deliberately has no send operation."""

    def __init__(self, db: Any):
        self._collection = db[COLLECTION].with_options(write_concern=WriteConcern("majority"))

    async def enqueue(self, intent_id: str, expires_at: datetime, *, session: Any) -> None:
        if (not _valid_id(intent_id) or not isinstance(expires_at, datetime)
                or expires_at.utcoffset() is None or getattr(session, "in_transaction", None) is not True):
            raise ValueError("Invalid synthetic intent or transaction")
        document = {"_id": intent_id, "state": "pending", "expires_at": expires_at.astimezone(timezone.utc)}
        try:
            result = await asyncio.wait_for(self._collection.insert_one(document, session=session),
                                            timeout=OPERATION_TIMEOUT_SECONDS)
            if getattr(result, "acknowledged", None) is not True:
                raise ValueError("Synthetic write was not acknowledged")
        except Exception:
            # Includes duplicate IDs, driver failures and uncertain writes. The
            # transaction owner decides how to abort/reconcile; no blind retries.
            raise OutboxUnavailable("Synthetic outbox unavailable") from None

    async def claim(self, intent_id: str, *, lease_seconds: int = 30) -> SyntheticLease | None:
        if not _valid_id(intent_id) or type(lease_seconds) is not int or not 1 <= lease_seconds <= 60:
            raise ValueError("Invalid synthetic claim")
        token = new_id()
        eligible = {"$or": [
            {"$and": _typed_equals("state", "pending") + [
                {"$eq": [{"$type": "$claim_token"}, "missing"]},
                {"$eq": [{"$type": "$lease_until"}, "missing"]},
            ]},
            {"$and": _typed_equals("state", "claimed") + [
                _valid_token_expr(),
                {"$eq": [{"$type": "$lease_until"}, "date"]}, {"$lte": ["$lease_until", "$$NOW"]},
            ]},
        ]}
        query = {"_id": intent_id, "$expr": {"$and": _live_expiry() + [eligible]}}
        update = [{"$set": {"state": "claimed", "claim_token": {"$literal": token},
                            "lease_until": {"$add": ["$$NOW", lease_seconds * 1000]}}}]
        document = await self._transition(query, update)
        if document is None:
            return None
        if document.get("_id") != intent_id or document.get("state") != "claimed" or document.get("claim_token") != token:
            raise OutboxUnavailable("Synthetic outbox unavailable")
        return SyntheticLease(intent_id, token)

    async def begin(self, lease: SyntheticLease) -> bool:
        self._validate_lease(lease)
        query = {"_id": lease.intent_id, "$expr": {"$and": _live_expiry()
                 + _typed_equals("state", "claimed") + _typed_equals("claim_token", lease.token) + [
                     {"$eq": [{"$type": "$lease_until"}, "date"]}, {"$gt": ["$lease_until", "$$NOW"]},
                 ]}}
        document = await self._transition(query, [{"$set": {"state": "sending", "lease_until": "$$REMOVE"}}])
        if document is None:
            return False
        if document.get("_id") != lease.intent_id or document.get("state") != "sending" or document.get("claim_token") != lease.token:
            raise OutboxUnavailable("Synthetic outbox unavailable")
        return True

    async def finish(self, lease: SyntheticLease, outcome: str) -> bool:
        self._validate_lease(lease)
        if not isinstance(outcome, str) or outcome not in {"accepted", "rejected", "unknown"}:
            raise ValueError("Invalid synthetic outcome")
        query = {"_id": lease.intent_id, "$expr": {"$and":
                 _typed_equals("state", "sending") + _typed_equals("claim_token", lease.token)}}
        document = await self._transition(query, [{"$set": {"state": {"$literal": outcome}}}])
        if document is None:
            return False
        if document.get("_id") != lease.intent_id or document.get("state") != outcome or document.get("claim_token") != lease.token:
            raise OutboxUnavailable("Synthetic outbox unavailable")
        return True

    @staticmethod
    def _validate_lease(lease: Any) -> None:
        if type(lease) is not SyntheticLease or not _valid_id(lease.intent_id) or not _valid_id(lease.token):
            raise ValueError("Invalid synthetic lease")

    async def _transition(self, query: dict[str, Any], update: list[dict[str, Any]]) -> dict[str, Any] | None:
        try:
            result = await asyncio.wait_for(self._collection.find_one_and_update(
                query, update, projection={"_id": 1, "state": 1, "claim_token": 1},
                return_document=ReturnDocument.AFTER, maxTimeMS=2000), timeout=OPERATION_TIMEOUT_SECONDS)
            if result is not None and not isinstance(result, dict):
                raise ValueError("Invalid synthetic transition result")
            return result
        except Exception:
            raise OutboxUnavailable("Synthetic outbox unavailable") from None
