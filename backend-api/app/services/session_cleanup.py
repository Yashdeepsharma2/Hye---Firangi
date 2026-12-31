"""Bounded best-effort cleanup of expired sessions; authorization never waits for it."""

import asyncio
from typing import Any

from pymongo import ReturnDocument
from pymongo.write_concern import WriteConcern

from app.core.logger import get_logger
from app.core.session_policy import OWNER_IDLE_MS, USER_IDLE_MS


class SessionCleanup:
    def __init__(self, db: Any, *, interval_seconds: float = 60, batch_size: int = 25):
        if (type(interval_seconds) not in (int, float) or not 0 < interval_seconds <= 86_400
                or type(batch_size) is not int or not 1 <= batch_size <= 100):
            raise ValueError("Invalid session cleanup configuration")
        self._db, self._interval, self._batch = db, interval_seconds, batch_size
        self._task: asyncio.Task[None] | None = None

    @staticmethod
    def _query(idle_ms: int, owner: bool) -> dict[str, Any]:
        query: dict[str, Any] = {"$expr": {"$and": [
            {"$eq": [{"$type": "$active_session_id"}, "string"]},
            {"$in": [{"$type": "$session_version"}, ["int", "long"]]},
            {"$gt": ["$session_version", 0]},
            {"$lt": ["$session_version", 2**63 - 1]},
            {"$or": [
                {"$and": [{"$eq": [{"$type": "$session_expires_at"}, "date"]},
                          {"$lte": ["$session_expires_at", "$$NOW"]}]},
                {"$in": [{"$type": "$session_last_activity_at"}, ["missing", "null"]]},
                {"$and": [{"$eq": [{"$type": "$session_last_activity_at"}, "date"]},
                          {"$lte": ["$session_last_activity_at", {"$subtract": ["$$NOW", idle_ms]}]}]},
            ]},
        ]}}
        if owner:
            query["_id"] = "primary"
        return query

    async def run_once(self) -> None:
        for collection, idle_ms, owner, limit in (("users", USER_IDLE_MS, False, self._batch),
                                                  ("owner_config", OWNER_IDLE_MS, True, 1)):
            records = self._db[collection].with_options(write_concern=WriteConcern("majority"))
            unset = {"active_session_id": None, "session_expires_at": None, "session_last_activity_at": None}
            if not owner:
                unset.update(session_started_at=None, session_phone_label=None)
            for _ in range(limit):
                # Selection and revocation are one atomic server-side update. A
                # concurrent touch/replacement makes the stale predicate false.
                doc = await asyncio.wait_for(records.find_one_and_update(self._query(idle_ms, owner),
                    {"$set": unset, "$inc": {"session_version": 1}},
                    return_document=ReturnDocument.AFTER, maxTimeMS=2000), timeout=3.0)
                if doc is None:
                    break

    def start(self) -> None:
        if self._task is not None:
            raise RuntimeError("Session cleanup already started")
        self._task = asyncio.create_task(self._run())

    async def _run(self) -> None:
        while True:
            await asyncio.sleep(self._interval)
            try:
                await self.run_once()
            except Exception:
                # No driver details, user data or blind immediate retry on an
                # uncertain write. Guards enforce expiry even when cleanup fails.
                get_logger().warning("", extra={"event": "session_cleanup_failed",
                                                 "error_code": "SESSION_CLEANUP_UNAVAILABLE"})

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
