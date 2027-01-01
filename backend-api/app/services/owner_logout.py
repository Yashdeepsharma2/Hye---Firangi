"""Revoke only the still-current owner session; no owner-account deletion."""
import asyncio
from datetime import datetime, timezone
from typing import Any

from pymongo.collation import Collation
from pymongo.write_concern import WriteConcern

from app.core.active_session import SessionRevoked
from app.core.owner_session import ActiveOwner
from app.core.security import InvalidAccessToken
from app.core.session_policy import OWNER_IDLE_MS, idle_live

_WRITE_TIMEOUT_SECONDS = 5.0


class OwnerLogoutUnavailable(RuntimeError):
    """The write could not be confirmed; it may nevertheless have committed."""


class OwnerLogoutService:
    def __init__(self, db: Any):
        self._db = db

    async def logout(self, owner: ActiveOwner) -> None:
        if (not isinstance(owner, ActiveOwner) or not isinstance(owner.email, str)
                or not isinstance(owner.session_id, str) or type(owner.session_version) is not int
                or not 1 <= owner.session_version < 2**63 - 1
                or not isinstance(owner.token_expires_at, datetime) or owner.token_expires_at.utcoffset() is None):
            raise OwnerLogoutUnavailable("Logout is temporarily unavailable")
        if owner.token_expires_at <= datetime.now(timezone.utc):
            raise InvalidAccessToken("Invalid access token")
        try:
            owners = self._db["owner_config"].with_options(write_concern=WriteConcern("majority"))
            # Motor update_one does not accept a maxTimeMS keyword. This is a
            # client-side timeout only; the server write may outlive it.
            result = await asyncio.wait_for(owners.update_one({
                "_id": "primary", "email": owner.email, "is_owner": True,
                "active_session_id": owner.session_id, "session_version": owner.session_version,
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$email"}, "string"]},
                    {"$eq": [{"$type": "$is_owner"}, "bool"]},
                    {"$eq": [{"$type": "$active_session_id"}, "string"]},
                    {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                    {"$gt": [owner.token_expires_at, "$$NOW"]},
                    *idle_live(OWNER_IDLE_MS),
                ]},
            }, {"$set": {"active_session_id": None, "session_expires_at": None,
                         "session_last_activity_at": None},
                "$inc": {"session_version": 1}}, collation=Collation(locale="simple")), timeout=_WRITE_TIMEOUT_SECONDS)
            if not result.acknowledged:
                raise OwnerLogoutUnavailable("Logout is temporarily unavailable")
            if result.matched_count == 0:
                raise SessionRevoked()
            if result.matched_count != 1 or result.modified_count != 1:
                raise OwnerLogoutUnavailable("Logout is temporarily unavailable")
        except SessionRevoked:
            raise
        except Exception:
            # A failed or timed-out write may have committed. Never blindly retry.
            raise OwnerLogoutUnavailable("Logout is temporarily unavailable") from None
