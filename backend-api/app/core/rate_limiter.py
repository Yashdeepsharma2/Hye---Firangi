"""Shared MongoDB-backed sliding-window rate limiter for future protected routes.

Each bucket update is atomic; IP and email buckets are consumed sequentially,
so rejection can conservatively consume an IP attempt. No raw identities are
persisted. Database failures fail closed; no in-process fallback bypasses limits.
"""

import asyncio
import hashlib
import hmac
import ipaddress
import json
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

from fastapi import HTTPException, Request
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from pymongo.write_concern import WriteConcern

from app.core.email import canonical_email


class RateLimitUnavailable(RuntimeError):
    """The limiter could not safely make a decision."""


@dataclass(frozen=True)
class Rule:
    limit: int
    window_seconds: int

    def __post_init__(self) -> None:
        if (type(self.limit) is not int or not 1 <= self.limit <= 10000
                or type(self.window_seconds) is not int or not 1 <= self.window_seconds <= 86400):
            raise ValueError("Invalid rate-limit rule")


@dataclass(frozen=True)
class Policy:
    ip: Rule
    email: Rule


# Conservative initial defaults; review against real usage and provider quotas.
POLICIES: dict[str, Policy] = {
    "integrity_challenge": Policy(ip=Rule(60, 900), email=Rule(20, 900)),
    "integrity_check": Policy(ip=Rule(60, 900), email=Rule(20, 900)),
    "owner_login": Policy(ip=Rule(20, 900), email=Rule(5, 900)),
    "login": Policy(ip=Rule(20, 900), email=Rule(5, 900)),
    "otp_send": Policy(ip=Rule(20, 3600), email=Rule(3, 3600)),
    "otp_verify": Policy(ip=Rule(50, 900), email=Rule(15, 900)),
    "code_redeem": Policy(ip=Rule(30, 900), email=Rule(5, 900)),
    "agent": Policy(ip=Rule(120, 60), email=Rule(60, 60)),
    "math": Policy(ip=Rule(120, 60), email=Rule(60, 60)),
    "profile": Policy(ip=Rule(120, 60), email=Rule(60, 60)),
    "catalog": Policy(ip=Rule(120, 60), email=Rule(60, 60)),
}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    retry_after: int = 0


def _canonical_ip(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Invalid client address")
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        raise ValueError("Invalid client address") from None
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return str(address)


def _pipeline(rule: Rule) -> list[dict[str, Any]]:
    """MongoDB 4.2+ update pipeline using server time and an atomic document update."""
    ms = rule.window_seconds * 1000
    return [
        {"$set": {
            "events": {"$filter": {"input": {"$ifNull": ["$events", []]}, "as": "event",
                                   "cond": {"$gt": ["$$event", {"$subtract": ["$$NOW", ms]}]}}},
            "observed_at": "$$NOW",
        }},
        {"$set": {"last_allowed": {"$lt": [{"$size": "$events"}, rule.limit]}}},
        {"$set": {
            "events": {"$cond": ["$last_allowed", {"$concatArrays": ["$events", ["$$NOW"]]}, "$events"]},
            "expires_at": {"$add": ["$$NOW", ms]},
        }},
    ]


class MongoWindowStore:
    def __init__(self, db: Any, *, timeout_seconds: float = 2.0):
        if timeout_seconds <= 0:
            raise ValueError("Invalid limiter timeout")
        # Acknowledged limiter decisions must survive a normal primary election.
        # Timeouts and write-concern errors remain unknown and fail closed.
        self._collection = db["rate_limit_windows"].with_options(write_concern=WriteConcern("majority"))
        self._timeout = timeout_seconds

    async def hit(self, bucket: str, rule: Rule) -> Decision:
        async def update() -> dict[str, Any] | None:
            async def attempt() -> dict[str, Any] | None:
                return await self._collection.find_one_and_update(
                    {"_id": bucket}, _pipeline(rule), upsert=True,
                    return_document=ReturnDocument.AFTER,
                )
            try:
                return await attempt()
            except DuplicateKeyError:
                # Another worker inserted this same _id during upsert. No write
                # from this failed operation was applied, so retry once.
                return await attempt()

        try:
            document = await asyncio.wait_for(update(), timeout=self._timeout)
            if not isinstance(document, dict) or type(document.get("last_allowed")) is not bool:
                raise ValueError("Invalid limiter response")
            now = document.get("observed_at")
            events = document.get("events")
            if (not isinstance(now, datetime) or now.utcoffset() is None
                    or not isinstance(events, list) or not 1 <= len(events) <= 10000
                    or any(not isinstance(t, datetime) or t.utcoffset() is None for t in events)):
                raise ValueError("Invalid limiter response")
            if any(t > now or (now - t).total_seconds() >= rule.window_seconds for t in events):
                raise ValueError("Invalid limiter response")
            if document["last_allowed"]:
                if len(events) > rule.limit:
                    raise ValueError("Invalid limiter response")
                return Decision(True)
            if len(events) < rule.limit:
                raise ValueError("Invalid limiter response")
            # A previous deployment may have used a larger limit. Wait until
            # enough events expire to get strictly below the current limit.
            blocking_event = sorted(events)[len(events) - rule.limit]
            wait = (blocking_event - now).total_seconds() + rule.window_seconds
            return Decision(False, max(1, math.ceil(wait)))
        except Exception:
            # A timeout may have consumed an attempt. Never expose DB errors or
            # retry an uncertain write in application code.
            raise RateLimitUnavailable("Rate limiting is unavailable") from None


class RateLimiter:
    def __init__(self, db: Any, *, secret: str | bytes, policies: Mapping[str, Policy] | None = None,
                 timeout_seconds: float = 2.0):
        key = secret.encode("utf-8") if isinstance(secret, str) else secret
        if not isinstance(key, bytes) or len(key.strip()) < 32:
            raise ValueError("Rate limiting requires a server secret of at least 32 bytes")
        self._key = key
        self._policies = dict(POLICIES if policies is None else policies)
        if not self._policies or any(not isinstance(item, Policy) for item in self._policies.values()):
            raise ValueError("Invalid rate-limit policies")
        self._store = MongoWindowStore(db, timeout_seconds=timeout_seconds)

    def _bucket(self, action: str, scope: str, subject: str) -> str:
        payload = json.dumps(["firangi-rate-v1", action, scope, subject], separators=(",", ":"),
                             ensure_ascii=True).encode("utf-8")
        return hmac.new(self._key, payload, hashlib.sha256).hexdigest()

    async def check(self, action: str, *, ip: str, email: str) -> Decision:
        if action not in self._policies:
            raise ValueError("Unknown rate-limit action")
        address = _canonical_ip(ip)
        policy = self._policies[action]
        ip_decision = await self._store.hit(self._bucket(action, "ip", address), policy.ip)
        if not ip_decision.allowed:
            return ip_decision
        # Invalid email input still consumes the IP bucket before rejection.
        identity = canonical_email(email)
        return await self._store.hit(self._bucket(action, "email", identity), policy.email)


async def enforce_rate_limit(request: Request, action: str, *, email: str) -> None:
    """Call from future routes before sensitive work; never trust forwarded headers here."""
    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is None or request.client is None:
        raise HTTPException(status_code=503, detail={"code": "RATE_LIMIT_UNAVAILABLE"})
    try:
        decision = await limiter.check(action, ip=request.client.host, email=email)
    except RateLimitUnavailable:
        raise HTTPException(status_code=503, detail={"code": "RATE_LIMIT_UNAVAILABLE"}) from None
    except ValueError:
        raise HTTPException(status_code=400, detail={"code": "INVALID_RATE_LIMIT_INPUT"}) from None
    if not decision.allowed:
        raise HTTPException(status_code=429, detail={"code": "RATE_LIMITED"},
                            headers={"Retry-After": str(decision.retry_after)})
