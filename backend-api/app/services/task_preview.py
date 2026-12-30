"""Disconnected, synthetic task-state and risk *previews*; never authorizes actions.

No model, route, real UI, files or notification data should be sent here.
"""
from enum import Enum
from threading import Lock


class Stage(str, Enum):
    OBSERVE = "observe"
    THINK = "think"
    ACT = "act"
    VERIFY = "verify"
    DONE = "done"
    STOPPED = "stopped"


class Outcome(str, Enum):
    PROGRESS = "progress"
    UNCHANGED = "unchanged"
    FINISHED = "finished"
    UNKNOWN = "unknown"


class PreviewAction(str, Enum):
    NAVIGATE = "navigate"
    SCROLL = "scroll"
    ENTER_TEXT = "enter_text"
    OTHER = "other"


class TaskPreview:
    """Bounded single-use simulator. Callers cannot feed text, IDs or screen contents.

    State transitions describe simulated activity, not execution or verification.
    """
    def __init__(self, max_steps: int = 8):
        if type(max_steps) is not int or not 1 <= max_steps <= 20:
            raise ValueError("Invalid step limit")
        self._max_steps = max_steps
        self._stage = Stage.OBSERVE
        self._steps = 0
        self._unchanged = 0
        self._lock = Lock()

    def status(self) -> tuple[Stage, int]:
        with self._lock:
            return self._stage, self._steps

    def abort(self) -> Stage:
        with self._lock:
            if self._stage is not Stage.DONE:
                self._stage = Stage.STOPPED
            return self._stage

    def observed(self) -> Stage:
        with self._lock:
            if self._stage is Stage.OBSERVE:
                self._stage = Stage.THINK
            return self._stage

    def proposed(self, action: PreviewAction) -> Stage:
        with self._lock:
            if self._stage is not Stage.THINK:
                return self._stage
            if not isinstance(action, PreviewAction):
                self._stage = Stage.STOPPED
            elif self._steps >= self._max_steps:
                self._stage = Stage.STOPPED
            else:
                self._stage = Stage.ACT
            return self._stage

    def acted(self) -> Stage:
        with self._lock:
            if self._stage is Stage.ACT:
                self._steps += 1
                self._stage = Stage.VERIFY
            return self._stage

    def verified(self, outcome: Outcome) -> Stage:
        with self._lock:
            if self._stage is not Stage.VERIFY:
                return self._stage
            if not isinstance(outcome, Outcome) or outcome is Outcome.UNKNOWN:
                self._stage = Stage.STOPPED
            elif outcome is Outcome.FINISHED:
                self._stage = Stage.DONE
            elif outcome is Outcome.UNCHANGED:
                self._unchanged += 1
                self._stage = Stage.STOPPED if self._unchanged >= 2 else Stage.OBSERVE
            else:
                self._unchanged = 0
                self._stage = Stage.OBSERVE
            return self._stage


class Risk(str, Enum):
    PAYMENT = "payment"
    CALL = "call"
    DELETE = "delete"
    IDENTITY_DOCUMENT = "identity_document"
    AMBIGUOUS_RECIPIENT = "ambiguous_recipient"
    FILE_SHARE = "file_share"
    OTHER = "other"


class RiskAdvice(str, Enum):
    CONFIRM_WITH_USER = "confirm_with_user"
    STOP_UNKNOWN = "stop_unknown"


def risk_advice(risks: object) -> RiskAdvice:
    """Untrusted labels cannot certify safety. No positive authorization is returned."""
    if (not isinstance(risks, (list, tuple)) or not 1 <= len(risks) <= len(Risk)
            or any(not isinstance(risk, Risk) for risk in risks) or Risk.OTHER in risks):
        return RiskAdvice.STOP_UNKNOWN
    return RiskAdvice.CONFIRM_WITH_USER


class RecoverySituation(str, Enum):
    FORM_ERROR = "form_error"
    BROWSER_ERROR = "browser_error"
    DOWNLOAD = "download"
    UNKNOWN = "unknown"


def recovery_advice(situation: object) -> str:
    """Static guidance, no browser, content URI, share intent, retry or files."""
    return {
        RecoverySituation.FORM_ERROR: "Ask the user to inspect the form; do not resubmit automatically.",
        RecoverySituation.BROWSER_ERROR: "Ask the user to inspect the browser; do not navigate automatically.",
        RecoverySituation.DOWNLOAD: "Ask the user to review the file and choose whether to share it.",
    }.get(situation, "Stop and ask the user for help.") if isinstance(situation, RecoverySituation) else "Stop and ask the user for help."


class DocumentAdvice(str, Enum):
    NO_DOCUMENT_CONTENT = "no_document_content"


def document_advice() -> DocumentAdvice:
    """A placeholder, not a redactor, document reader, history store or UI."""
    return DocumentAdvice.NO_DOCUMENT_CONTENT
