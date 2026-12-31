"""Disconnected synthetic recovery protocol. It neither observes nor executes anything.

Tokens are local sequence numbers, not authentication, UI freshness, or consent.
Never feed real screens, secrets, model proposals or use as an action guard.
"""
from enum import Enum
from threading import Lock


class PreviewState(str, Enum):
    NEED_OBSERVATION = "need_observation"
    PLANNING = "planning"
    WAIT_USER = "wait_user"
    STOPPED = "stopped"


class PreviewObservation(str, Enum):
    PROGRESS = "progress"
    UNCHANGED = "unchanged"
    FAILED = "failed"
    OBSTRUCTED = "obstructed"
    UNKNOWN = "unknown"


class RecoveryPreview:
    """A bounded, single-use toy state machine for synthetic input only.

    Caller reports outcomes; no data source, user identity, task identity or
    actual UI is trusted or inspected. A positive state grants no permission.
    """
    def __init__(self, *, max_observations: int = 12, max_handoffs: int = 3):
        if (type(max_observations) is not int or not 1 <= max_observations <= 12
                or type(max_handoffs) is not int or not 0 <= max_handoffs <= 3):
            raise ValueError("Invalid preview limits")
        self._max_observations, self._max_handoffs = max_observations, max_handoffs
        self._state = PreviewState.NEED_OBSERVATION
        self._serial = self._observations = self._handoffs = self._unchanged = 0
        self._pending: int | None = None
        self._handoff_ticket: int | None = None
        self._lock = Lock()

    def state(self) -> PreviewState:
        with self._lock:
            return self._state

    def stop(self) -> PreviewState:
        with self._lock:
            self._pending = None
            self._handoff_ticket = None
            self._state = PreviewState.STOPPED
            return self._state

    def request_observation(self) -> int | None:
        """Issue at most one outstanding synthetic observation ticket."""
        with self._lock:
            if self._state is not PreviewState.NEED_OBSERVATION or self._pending is not None:
                return None
            if self._observations >= self._max_observations:
                self._state = PreviewState.STOPPED
                return None
            self._serial += 1
            self._pending = self._serial
            return self._pending

    def report_observation(self, ticket: object, observation: object) -> PreviewState:
        with self._lock:
            # Late, duplicated, incorrect and malformed tickets cannot consume the pending one.
            if (self._state is not PreviewState.NEED_OBSERVATION or type(ticket) is not int
                    or self._pending is None or ticket != self._pending):
                return self._state
            self._pending = None
            self._observations += 1
            if not isinstance(observation, PreviewObservation):
                self._state = PreviewState.STOPPED
            elif observation is PreviewObservation.PROGRESS:
                self._unchanged = 0
                self._state = PreviewState.PLANNING
            elif observation is PreviewObservation.UNCHANGED and self._unchanged == 0:
                self._unchanged = 1
            else:
                self._handoffs += 1
                self._unchanged = 0
                self._state = (PreviewState.WAIT_USER if self._handoffs <= self._max_handoffs
                               else PreviewState.STOPPED)
                if self._state is PreviewState.WAIT_USER:
                    self._handoff_ticket = self._handoffs
            return self._state

    def finish_planning(self) -> PreviewState:
        """End a simulated planning stage; no action is represented or executed."""
        with self._lock:
            if self._state is PreviewState.PLANNING:
                self._state = PreviewState.NEED_OBSERVATION
            return self._state

    def handoff_ticket(self) -> int | None:
        """Return an in-process sequence only; it is not a security token."""
        with self._lock:
            return self._handoff_ticket if self._state is PreviewState.WAIT_USER else None

    def user_reported_continue(self, ticket: object, confirmed: object) -> PreviewState:
        """Require another observation after handoff; a boolean is not consent."""
        with self._lock:
            if (self._state is PreviewState.WAIT_USER and type(ticket) is int
                    and self._handoff_ticket is not None and ticket == self._handoff_ticket):
                self._handoff_ticket = None
                self._state = (PreviewState.NEED_OBSERVATION if confirmed is True else PreviewState.STOPPED)
            return self._state
