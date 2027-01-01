"""Fail-closed bearer authentication against current MongoDB user session state."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import SecretStr
from pymongo import ReadPreference, ReturnDocument
from pymongo.collation import Collation
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.security import InvalidAccessToken, verify_access_token
from app.core.session_policy import USER_IDLE_MS, idle_live

_READ_TIMEOUT_SECONDS = 3.0
_MONGO_MAX_TIME_MS = 2000


class SessionRevoked(Exception):
    """The valid token does not match an active verified user session."""


class SessionCheckUnavailable(RuntimeError):
    """The current session could not safely be checked."""


@dataclass(frozen=True, repr=False)
class ActiveSession:
    """Internal principal. Never return, log, or trust it after its request."""
    user_id: ObjectId
    email: str
    session_id: str
    session_version: int
    session_expires_at: datetime
    token_expires_at: datetime


class ActiveSessionGuard:
    """Validate one user token and perform a fresh primary linearizable read."""

    def __init__(self, db: Any, *, secret: SecretStr):
        value = secret.get_secret_value()
        if len(value.encode("utf-8").strip()) < 32:
            raise ValueError("Session checks require a server signing secret")
        self._db, self._secret = db, value

    async def validate(self, token: str) -> ActiveSession:
        claims = verify_access_token(token, secret=self._secret)
        # Owner sessions use the separate owner-only authorization guard.
        if claims["role"] != "user":
            raise InvalidAccessToken("Invalid access token")
        try:
            users = self._db["users"].with_options(
                read_preference=ReadPreference.PRIMARY, read_concern=ReadConcern("linearizable"))
            # Email has a required unique index; linearizable reads must identify
            # a single document. Expiry is checked using MongoDB's server time.
            doc = await asyncio.wait_for(users.find_one({
                "email": claims["email"],
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                ]},
            }, {"_id": 1, "email": 1, "email_verified": 1, "is_banned": 1,
                "active_session_id": 1, "session_version": 1, "session_expires_at": 1},
                hint="users_email_unique", max_time_ms=_MONGO_MAX_TIME_MS), timeout=_READ_TIMEOUT_SECONDS)
        except Exception:
            # Includes unavailable/non-primary or unsupported linearizable reads.
            # Never expose MongoDB errors, email, JWT, session ID or connection URI.
            raise SessionCheckUnavailable("Session check is temporarily unavailable") from None
        if doc is None:
            raise SessionRevoked()
        if not isinstance(doc, dict) or not isinstance(doc.get("_id"), ObjectId):
            raise SessionCheckUnavailable("Session check is temporarily unavailable")
        expiry, version = doc.get("session_expires_at"), doc.get("session_version")
        if (not isinstance(doc.get("email"), str) or doc["email"] != claims["email"]
                or doc.get("email_verified") is not True or doc.get("is_banned") is not False
                or not isinstance(doc.get("active_session_id"), str)
                or doc["active_session_id"] != claims["session_id"]
                or not isinstance(version, int) or isinstance(version, bool) or version != claims["session_version"]
                or not isinstance(expiry, datetime) or expiry.utcoffset() is None
                or expiry <= datetime.now(timezone.utc)):
            raise SessionRevoked()
        # Fresh state must still match at the atomic majority-write touch. This
        # prevents an idle, revoked or replaced session from being revived.
        try:
            touch = self._db["users"].with_options(write_concern=WriteConcern("majority"))
            updated = await asyncio.wait_for(touch.find_one_and_update({
                "_id": doc["_id"], "email": claims["email"], "email_verified": True, "is_banned": False,
                "active_session_id": claims["session_id"], "session_version": claims["session_version"],
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$email"}, "string"]},
                    {"$eq": [{"$type": "$email_verified"}, "bool"]},
                    {"$eq": [{"$type": "$is_banned"}, "bool"]},
                    {"$eq": [{"$type": "$active_session_id"}, "string"]},
                    {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                    {"$gt": [datetime.fromtimestamp(claims["exp"], timezone.utc), "$$NOW"]},
                    *idle_live(USER_IDLE_MS),
                ]},
            }, {"$currentDate": {"session_last_activity_at": True}},
                return_document=ReturnDocument.AFTER, maxTimeMS=_MONGO_MAX_TIME_MS,
                collation=Collation(locale="simple")), timeout=_READ_TIMEOUT_SECONDS)
        except Exception:
            raise SessionCheckUnavailable("Session check is temporarily unavailable") from None
        if updated is None:
            raise SessionRevoked()
        # A token may expire while waiting for the database. Recheck after the write.
        verified = verify_access_token(token, secret=self._secret)
        return ActiveSession(user_id=doc["_id"], email=claims["email"], session_id=claims["session_id"],
                             session_version=version, session_expires_at=expiry,
                             token_expires_at=datetime.fromtimestamp(verified["exp"], timezone.utc))


def _bearer_token(request: Request) -> str:
    headers = request.headers.getlist("authorization")
    if len(headers) != 1:
        raise InvalidAccessToken("Invalid access token")
    value = headers[0]
    pieces = value.split(" ")
    if (len(pieces) != 2 or pieces[0].lower() != "bearer" or not pieces[1]
            or len(pieces[1]) > 8192 or any(char.isspace() for char in pieces[1])):
        raise InvalidAccessToken("Invalid access token")
    return pieces[1]


_bearer_scheme = HTTPBearer(auto_error=False)


async def require_active_session(
    request: Request, _credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme)
) -> ActiveSession:
    """FastAPI dependency for user-only routes; call on every protected request."""
    try:
        token = _bearer_token(request)
        guard = getattr(request.app.state, "active_session_guard", None)
        if guard is None:
            raise SessionCheckUnavailable("Session check is temporarily unavailable")
        return await guard.validate(token)
    except InvalidAccessToken:
        raise HTTPException(status_code=401, detail={"code": "INVALID_ACCESS_TOKEN"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except SessionRevoked:
        raise HTTPException(status_code=401, detail={"code": "SESSION_REVOKED"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except SessionCheckUnavailable:
        raise HTTPException(status_code=503, detail={"code": "SESSION_CHECK_UNAVAILABLE"}) from None
