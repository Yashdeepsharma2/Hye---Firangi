"""Atomically clear only the authenticated, still-current user session."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.collation import Collation
from pymongo.write_concern import WriteConcern

from app.core.active_session import ActiveSession, SessionRevoked
from app.core.security import InvalidAccessToken
from app.core.session_policy import USER_IDLE_MS, idle_live

_WRITE_TIMEOUT_SECONDS = 5.0


class LogoutUnavailable(RuntimeError):
    """The logout write failed or its outcome is unknown."""


class LogoutService:
    def __init__(self, db: Any):
        self._db = db

    async def logout(self, session: ActiveSession) -> None:
        """Compare-and-set the active session; never clear a replacement session."""
        if (not isinstance(session, ActiveSession) or not isinstance(session.user_id, ObjectId)
                or not isinstance(session.email, str) or not isinstance(session.session_id, str)
                or not isinstance(session.session_version, int) or isinstance(session.session_version, bool)
                or not 1 <= session.session_version < 2**63 - 1
                or not isinstance(session.token_expires_at, datetime)
                or session.token_expires_at.utcoffset() is None):
            raise LogoutUnavailable("Logout is temporarily unavailable")
        if session.token_expires_at <= datetime.now(timezone.utc):
            raise InvalidAccessToken("Invalid access token")
        try:
            users = self._db["users"].with_options(write_concern=WriteConcern("majority"))
            result = await asyncio.wait_for(users.update_one({
                "_id": session.user_id, "email": session.email,
                "email_verified": True, "is_banned": False,
                "active_session_id": session.session_id, "session_version": session.session_version,
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$email"}, "string"]},
                    {"$eq": [{"$type": "$email_verified"}, "bool"]},
                    {"$eq": [{"$type": "$is_banned"}, "bool"]},
                    {"$eq": [{"$type": "$active_session_id"}, "string"]},
                    {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                    {"$gt": [session.token_expires_at, "$$NOW"]},
                    *idle_live(USER_IDLE_MS),
                ]},
            }, {"$set": {"active_session_id": None, "session_expires_at": None,
                         "session_started_at": None, "session_last_activity_at": None, "session_phone_label": None},
                "$inc": {"session_version": 1}}, collation=Collation(locale="simple")), timeout=_WRITE_TIMEOUT_SECONDS)
            if not result.acknowledged:
                raise LogoutUnavailable("Logout is temporarily unavailable")
            if result.matched_count == 0:
                raise SessionRevoked()
            if result.matched_count != 1 or result.modified_count != 1:
                raise LogoutUnavailable("Logout is temporarily unavailable")
        except SessionRevoked:
            raise
        except Exception:
            # Includes timeout and uncertain write outcomes. Do not retry blindly,
            # expose exception contents, or report success without acknowledgment.
            raise LogoutUnavailable("Logout is temporarily unavailable") from None
