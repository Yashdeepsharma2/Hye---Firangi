"""Fresh owner-only authorization with atomic idle-session activity update."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr
from pymongo import ReadPreference, ReturnDocument
from pymongo.collation import Collation
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.core.active_session import (_bearer_scheme, _bearer_token, SessionCheckUnavailable, SessionRevoked,
                                     _READ_TIMEOUT_SECONDS, _MONGO_MAX_TIME_MS)
from app.core.security import InvalidAccessToken, verify_access_token
from app.core.session_policy import OWNER_IDLE_MS, idle_live


@dataclass(frozen=True, repr=False)
class ActiveOwner:
    email: str
    session_id: str
    session_version: int
    token_expires_at: datetime


class OwnerSessionGuard:
    def __init__(self, db: Any, *, secret: SecretStr):
        value = secret.get_secret_value()
        if len(value.encode("utf-8").strip()) < 32:
            raise ValueError("Owner session checks require a server signing secret")
        self._db, self._secret = db, value

    async def validate(self, token: str) -> ActiveOwner:
        claims = verify_access_token(token, secret=self._secret)
        if claims["role"] != "owner":
            raise InvalidAccessToken("Invalid access token")
        try:
            owners = self._db["owner_config"].with_options(read_preference=ReadPreference.PRIMARY,
                                                           read_concern=ReadConcern("linearizable"))
            doc = await asyncio.wait_for(owners.find_one({
                "_id": "primary", "$expr": {"$and": [
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                ]},
            }, {"_id": 1, "email": 1, "is_owner": 1, "active_session_id": 1,
                "session_version": 1, "session_expires_at": 1},
                hint="_id_", max_time_ms=_MONGO_MAX_TIME_MS), timeout=_READ_TIMEOUT_SECONDS)
        except Exception:
            raise SessionCheckUnavailable("Session check is temporarily unavailable") from None
        if doc is None:
            raise SessionRevoked()
        if not isinstance(doc, dict) or doc.get("_id") != "primary":
            raise SessionCheckUnavailable("Session check is temporarily unavailable")
        expiry, version = doc.get("session_expires_at"), doc.get("session_version")
        if (not isinstance(doc.get("email"), str) or doc["email"] != claims["email"]
                or doc.get("is_owner") is not True
                or not isinstance(doc.get("active_session_id"), str) or doc["active_session_id"] != claims["session_id"]
                or not isinstance(version, int) or isinstance(version, bool) or version != claims["session_version"]
                or not isinstance(expiry, datetime) or expiry.utcoffset() is None
                or expiry <= datetime.now(timezone.utc)):
            raise SessionRevoked()
        try:
            owners = self._db["owner_config"].with_options(write_concern=WriteConcern("majority"))
            changed = await asyncio.wait_for(owners.find_one_and_update({
                "_id": "primary", "email": claims["email"], "is_owner": True,
                "active_session_id": claims["session_id"], "session_version": claims["session_version"],
                "$expr": {"$and": [
                    {"$eq": [{"$type": "$email"}, "string"]},
                    {"$eq": [{"$type": "$is_owner"}, "bool"]},
                    {"$eq": [{"$type": "$active_session_id"}, "string"]},
                    {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
                    {"$eq": [{"$type": "$session_expires_at"}, "date"]},
                    {"$gt": ["$session_expires_at", "$$NOW"]},
                    {"$gt": [datetime.fromtimestamp(claims["exp"], timezone.utc), "$$NOW"]},
                    *idle_live(OWNER_IDLE_MS),
                ]},
            }, {"$currentDate": {"session_last_activity_at": True}},
                return_document=ReturnDocument.AFTER, maxTimeMS=_MONGO_MAX_TIME_MS,
                collation=Collation(locale="simple")), timeout=_READ_TIMEOUT_SECONDS)
        except Exception:
            raise SessionCheckUnavailable("Session check is temporarily unavailable") from None
        if changed is None:
            raise SessionRevoked()
        verified = verify_access_token(token, secret=self._secret)
        return ActiveOwner(email=claims["email"], session_id=claims["session_id"],
                           session_version=claims["session_version"],
                           token_expires_at=datetime.fromtimestamp(verified["exp"], timezone.utc))


async def require_active_owner(request: Request, _credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme)) -> ActiveOwner:
    try:
        token = _bearer_token(request)
        guard = getattr(request.app.state, "owner_session_guard", None)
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
