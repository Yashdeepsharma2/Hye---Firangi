"""Conservative recovery advice only; never operates UI or retries an action."""
from enum import Enum
import threading


class Observation(str, Enum):
    PROGRESS = "progress"
    UNCHANGED = "unchanged"
    NAVIGATION_FAILED = "navigation_failed"
    OBSTRUCTED = "obstructed"
    UNKNOWN = "unknown"


class Advice(str, Enum):
    CONTINUE = "continue"
    OBSERVE_ONCE = "observe_once"
    ASK_USER = "ask_user"
    STOP = "stop"


class RecoveryBudget:
    """Per-task, single-use conservative state; terminate/stop is permanent."""
    def __init__(self, max_observations: int = 12, max_recoveries: int = 3):
        if (type(max_observations) is not int or not 1 <= max_observations <= 12
                or type(max_recoveries) is not int or not 0 <= max_recoveries <= 3):
            raise ValueError("Invalid recovery budget")
        self._max_observations, self._max_recoveries = max_observations, max_recoveries
        self._observations = self._recoveries = self._unchanged = 0
        self._stopped = False
        self._waiting = False
        self._lock = threading.Lock()

    def stop(self) -> None:
        with self._lock:
            self._stopped = True

    def resume_after_user(self, confirmed: bool) -> bool:
        """Caller must obtain actual informed confirmation; a boolean is not proof of consent."""
        with self._lock:
            if self._stopped or not self._waiting:
                return False
            if confirmed is not True:
                self._stopped = True
                return False
            self._waiting = False
            return True

    def observe(self, observation: Observation) -> Advice:
        with self._lock:
            if self._stopped:
                return Advice.STOP
            if not isinstance(observation, Observation):
                self._stopped = True
                return Advice.STOP
            self._observations += 1
            if self._observations > self._max_observations:
                self._stopped = True
                return Advice.STOP
            if self._waiting:
                return Advice.ASK_USER
            if observation is Observation.PROGRESS:
                self._unchanged = 0
                return Advice.CONTINUE
            self._recoveries += 1
            if self._recoveries > self._max_recoveries:
                self._stopped = True
                return Advice.STOP
            if observation is Observation.UNCHANGED:
                self._unchanged += 1
                if self._unchanged == 1:
                    return Advice.OBSERVE_ONCE
            # Obstruction/unknown/failure never authorizes a tap, dismiss or back action.
            self._waiting = True
            return Advice.ASK_USER
