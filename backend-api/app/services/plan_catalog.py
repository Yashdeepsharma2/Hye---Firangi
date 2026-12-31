"""Read-only, explicitly enabled public catalog. It never offers checkout or grants quota."""
import asyncio
from datetime import datetime, timezone
import unicodedata
from typing import Any

from pydantic import ValidationError
from pymongo import ASCENDING, ReadPreference
from pymongo.read_concern import ReadConcern

from app.core.active_session import ActiveSession, SessionRevoked
from app.core.security import InvalidAccessToken
from app.models.plan import Plan


class CatalogUnavailable(RuntimeError):
    pass


def _check_session_time(session: ActiveSession) -> None:
    if (type(session) is not ActiveSession or not isinstance(session.token_expires_at, datetime)
            or not isinstance(session.session_expires_at, datetime)
            or session.token_expires_at.utcoffset() is None or session.session_expires_at.utcoffset() is None):
        raise CatalogUnavailable("Catalog temporarily unavailable")
    now = datetime.now(timezone.utc)
    if session.token_expires_at <= now:
        raise InvalidAccessToken("Invalid access token")
    if session.session_expires_at <= now:
        raise SessionRevoked()


def _safe_name(value: str) -> bool:
    # Do not allow invisible directional controls, malformed Unicode or multiline labels.
    forbidden = {"\u061c", "\u200e", "\u200f", "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
                 "\u2066", "\u2067", "\u2068", "\u2069"}
    return bool(value.strip()) and all(unicodedata.category(c) not in ("Cc", "Cs") and c not in forbidden for c in value)


class PlanCatalog:
    """Bounded majority read, strict records and allowlisted public output."""
    def __init__(self, db: Any, *, timeout_seconds: float = 3.0):
        self._db = db
        self._timeout = timeout_seconds

    async def list_public(self, session: ActiveSession) -> list[dict[str, Any]]:
        _check_session_time(session)
        query = {"is_active": True, "is_public": True, "is_owner_only": False, "unlimited": False,
                 "$expr": {"$and": [{"$eq": [{"$type": f"${name}"}, "bool"]} for name in
                                      ("is_active", "is_public", "is_owner_only", "unlimited")]}}
        try:
            plans = self._db["plans"].with_options(read_preference=ReadPreference.PRIMARY,
                                                   read_concern=ReadConcern("majority"))
            cursor = plans.find(query, max_time_ms=2000).sort("plan_id", ASCENDING).limit(51)
            records = await asyncio.wait_for(cursor.to_list(length=51), timeout=self._timeout)
        except Exception:
            raise CatalogUnavailable("Catalog temporarily unavailable") from None
        _check_session_time(session)
        if not isinstance(records, list) or len(records) > 50:
            raise CatalogUnavailable("Catalog temporarily unavailable")
        result = []
        seen = set()
        try:
            for raw in records:
                plan = Plan.model_validate(raw, strict=True)
                if (not plan.is_active or not plan.is_public or plan.is_owner_only or plan.unlimited
                        or plan.plan_id.lower() == "owner" or plan.plan_id in seen or not _safe_name(plan.display_name)
                        or plan.price_inr > 1_000_000_000 or raw.get("display_name") != plan.display_name):
                    raise ValueError("Invalid public plan")
                seen.add(plan.plan_id)
                result.append({"plan_id": plan.plan_id, "name": plan.display_name,
                               "price_inr": plan.price_inr, "billing_interval": plan.billing_interval})
        except (ValidationError, ValueError, TypeError, AttributeError, UnicodeError):
            raise CatalogUnavailable("Catalog temporarily unavailable") from None
        return result
