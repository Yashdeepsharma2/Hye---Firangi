"""Read minimal account details only while the same user session remains current."""
import asyncio
from datetime import datetime, timezone
import re
from typing import Any

from bson import ObjectId
from pymongo import ReadPreference
from pymongo.collation import Collation
from pymongo.read_concern import ReadConcern

from app.core.active_session import ActiveSession, SessionRevoked
from app.core.security import InvalidAccessToken
from app.core.session_policy import USER_IDLE_MS, idle_live


_READ_TIMEOUT_SECONDS = 3.0
_MONGO_MAX_TIME_MS = 2000


class ProfileUnavailable(RuntimeError):
    pass


class UserProfileService:
    def __init__(self, db: Any):
        self._db = db

    @staticmethod
    def _query(session: ActiveSession) -> dict:
        if (type(session) is not ActiveSession or not isinstance(session.user_id, ObjectId)
                or not isinstance(session.email, str) or not isinstance(session.session_id, str)
                or not session.session_id or type(session.session_version) is not int or session.session_version < 1
                or not isinstance(session.token_expires_at, datetime) or session.token_expires_at.utcoffset() is None
                or not isinstance(session.session_expires_at, datetime) or session.session_expires_at.utcoffset() is None):
            raise ProfileUnavailable("Profile temporarily unavailable")
        if session.token_expires_at <= datetime.now(timezone.utc):
            raise InvalidAccessToken("Invalid access token")
        return {
                "_id": session.user_id, "email": session.email, "email_verified": True, "is_banned": False,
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
            }

    async def read(self, session: ActiveSession) -> dict[str, str]:
        query = self._query(session)
        try:
            users = self._db["users"].with_options(read_preference=ReadPreference.PRIMARY,
                                                   read_concern=ReadConcern("linearizable"))
            doc = await asyncio.wait_for(users.find_one(query, {"_id": 0, "name": 1, "email": 1, "language_pref": 1},
                hint="_id_", max_time_ms=_MONGO_MAX_TIME_MS,
                collation=Collation(locale="simple")), timeout=_READ_TIMEOUT_SECONDS)
        except Exception:
            # Never return database details, query, identity, or session/token data.
            raise ProfileUnavailable("Profile temporarily unavailable") from None
        if doc is None:
            raise SessionRevoked()
        now = datetime.now(timezone.utc)
        if session.token_expires_at <= now:
            raise InvalidAccessToken("Invalid access token")
        if session.session_expires_at <= now:
            raise SessionRevoked()
        if not isinstance(doc, dict):
            raise ProfileUnavailable("Profile temporarily unavailable")
        name, email, language = doc.get("name"), doc.get("email"), doc.get("language_pref")
        if (not isinstance(name, str) or not name.strip() or len(name) > 100
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)
                or not isinstance(email, str) or email != session.email
                or not isinstance(language, str)
                or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", language)
                or len(language) > 20):
            raise ProfileUnavailable("Profile temporarily unavailable")
        try:
            # Broken text must not reach JSON encoding or generate a server error.
            name.encode("utf-8")
            email.encode("utf-8")
        except UnicodeError:
            raise ProfileUnavailable("Profile temporarily unavailable") from None
        return {"name": name, "email": email, "language_pref": language}
