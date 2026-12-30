"""Opt-in, process-local context primitive; not connected to routes or the model gateway."""
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import threading
import time
import uuid
from typing import Callable, Literal

from bson import ObjectId

from app.core.active_session import ActiveSession
from app.core.safe_text import ensure_safe_unicode


class ContextUnavailable(RuntimeError):
    pass


@dataclass(frozen=True, repr=False)
class Turn:
    role: Literal["user", "assistant"]
    text: str = field(repr=False)


@dataclass(frozen=True, repr=False)
class Snapshot:
    task_id: str
    task: str = field(repr=False)
    history: tuple[Turn, ...] = field(repr=False)


@dataclass(repr=False)
class _Entry:
    task_id: str
    task: str
    expires_at: float
    session_deadline: datetime
    history: deque[Turn] = field(default_factory=deque)
    chars: int = 0


def _principal(session: ActiveSession, *, require_live: bool = True, now: datetime | None = None) -> tuple[ObjectId, str, int]:
    # The caller must have verified the session for this request. This object
    # is not itself proof of identity, freshness, consent, or authorization.
    if (type(session) is not ActiveSession or not isinstance(session.user_id, ObjectId)
            or not isinstance(session.session_id, str) or len(session.session_id) > 64
            or type(session.session_version) is not int or session.session_version < 0
            or not session.session_id
            or not isinstance(session.token_expires_at, datetime)
            or not isinstance(session.session_expires_at, datetime)
            or session.token_expires_at.utcoffset() is None or session.session_expires_at.utcoffset() is None):
        raise ContextUnavailable("Context unavailable")
    now = now if now is not None else datetime.now(timezone.utc)
    if require_live and (session.token_expires_at <= now or session.session_expires_at <= now):
        raise ContextUnavailable("Context unavailable")
    return session.user_id, session.session_id, session.session_version


def _text(value: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ContextUnavailable("Context unavailable")
    try:
        ensure_safe_unicode(value)
    except ValueError:
        raise ContextUnavailable("Context unavailable") from None
    return value.strip()


class ContextMemory:
    """Bounded memory; expiry is lazy, not secure erasure or durable conversation history."""
    def __init__(self, *, clock: Callable[[], float] = time.monotonic,
                 wall_clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                 capacity: int = 128, ttl_seconds: int = 900):
        if type(capacity) is not int or not 1 <= capacity <= 128 or type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 900:
            raise ValueError("Invalid context limits")
        self._clock, self._wall_clock, self._capacity, self._ttl = clock, wall_clock, capacity, ttl_seconds
        self._entries: dict[tuple[ObjectId, str, int], _Entry] = {}
        self._lock = threading.Lock()
        self._last_time = 0.0

    def _now(self) -> tuple[float, datetime]:
        now, wall = self._clock(), self._wall_clock()
        if (not isinstance(now, (float, int)) or isinstance(now, bool) or not math.isfinite(now)
                or now < self._last_time or not isinstance(wall, datetime) or wall.utcoffset() is None):
            # Never extend retained context after an invalid clock reading.
            self._entries.clear()
            raise ContextUnavailable("Context unavailable")
        self._last_time = float(now)
        for key, item in list(self._entries.items()):
            if item.expires_at <= now or item.session_deadline <= wall:
                del self._entries[key]
        return float(now), wall

    def begin(self, session: ActiveSession, task: str, *, consent: bool) -> str:
        if consent is not True:
            raise ContextUnavailable("Context unavailable")
        clean = _text(task, 400)
        with self._lock:
            now, wall = self._now()
            key = _principal(session, now=wall)
            if key not in self._entries and len(self._entries) >= self._capacity:
                raise ContextUnavailable("Context unavailable")
            deadline = min(session.token_expires_at, session.session_expires_at)
            # Monotonic deadline also prevents wall-clock rollback extending retention.
            lifetime = min(float(self._ttl), (deadline - wall).total_seconds())
            if lifetime <= 0:
                raise ContextUnavailable("Context unavailable")
            task_id = str(uuid.uuid4())
            self._entries[key] = _Entry(task_id=task_id, task=clean, expires_at=now + lifetime,
                                        session_deadline=deadline)
            return task_id

    def append(self, session: ActiveSession, task_id: str, role: Literal["user", "assistant"], text: str) -> None:
        clean = _text(text, 800)
        if role not in ("user", "assistant") or not isinstance(task_id, str):
            raise ContextUnavailable("Context unavailable")
        with self._lock:
            _, wall = self._now()
            key = _principal(session, now=wall)
            entry = self._entries.get(key)
            if entry is None or entry.task_id != task_id:
                raise ContextUnavailable("Context unavailable")
            entry.history.append(Turn(role=role, text=clean))
            entry.chars += len(clean)
            while len(entry.history) > 12 or entry.chars > 6000:
                entry.chars -= len(entry.history.popleft().text)

    def snapshot(self, session: ActiveSession, task_id: str) -> Snapshot:
        with self._lock:
            _, wall = self._now()
            key = _principal(session, now=wall)
            entry = self._entries.get(key)
            if entry is None or entry.task_id != task_id:
                raise ContextUnavailable("Context unavailable")
            return Snapshot(task_id=entry.task_id, task=entry.task, history=tuple(entry.history))

    def clear(self, session: ActiveSession) -> None:
        key = _principal(session, require_live=False)
        with self._lock:
            self._entries.pop(key, None)

    def expire_local(self) -> int:
        """Purge expired entries in this process on explicit call; no scheduler is installed."""
        with self._lock:
            before = len(self._entries)
            self._now()
            return before - len(self._entries)

    def withdraw_task(self, session: ActiveSession, task_id: str) -> bool:
        """Delete only the matching local task; stale withdrawals cannot erase a new task.

        Caller must independently authenticate and authorize withdrawal. Returns
        whether this process held the matching entry; not proof of global deletion.
        """
        key = _principal(session, require_live=False)
        if not isinstance(task_id, str) or len(task_id) != 36:
            raise ContextUnavailable("Context unavailable")
        with self._lock:
            entry = self._entries.get(key)
            if entry is None or entry.task_id != task_id:
                return False
            del self._entries[key]
            return True

    def clear_user_local(self, user_id: ObjectId) -> int:
        """Forget this user's entries in this process only; caller must authorize it.

        Does not stop later writes from stale session objects or clear other workers.
        """
        if type(user_id) is not ObjectId:
            raise ContextUnavailable("Context unavailable")
        with self._lock:
            keys = [key for key in self._entries if key[0] == user_id]
            for key in keys:
                del self._entries[key]
            return len(keys)

    def clear_all(self) -> None:
        with self._lock:
            self._entries.clear()
