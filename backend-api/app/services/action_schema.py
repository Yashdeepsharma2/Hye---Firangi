"""Untrusted model proposals only. Validation does not authorize or execute actions."""
from typing import Annotated, Literal, Union

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, TypeAdapter

from app.core.safe_text import ensure_safe_unicode


class StrictObject(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)


def _safe_text(value: object) -> object:
    # Run before whitespace normalization, without touching Pydantic's union discriminators.
    return ensure_safe_unicode(value) if isinstance(value, str) else value


ShortText = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=500, strip_whitespace=True),
                      BeforeValidator(_safe_text)]
LongText = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2000, strip_whitespace=True),
                     BeforeValidator(_safe_text)]
NodeId = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_.:-]+$")]
PackageName = Annotated[str, StringConstraints(strict=True, max_length=200, pattern=r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$")]
Coord = Annotated[int, Field(strict=True, ge=0, le=10000)]


class NodeTarget(StrictObject):
    kind: Literal["node"]
    node_id: NodeId


class PointTarget(StrictObject):
    kind: Literal["point"]
    x: Coord
    y: Coord


Target = Annotated[Union[NodeTarget, PointTarget], Field(discriminator="kind")]


class Tap(StrictObject):
    type: Literal["TAP"]
    target: Target


class LongPress(StrictObject):
    type: Literal["LONG_PRESS"]
    target: Target


class DoubleTap(StrictObject):
    type: Literal["DOUBLE_TAP"]
    target: Target


class TypeText(StrictObject):
    type: Literal["TYPE"]
    target: Target
    text: LongText = Field(repr=False)


class Swipe(StrictObject):
    type: Literal["SWIPE"]
    start: PointTarget
    end: PointTarget
    duration_ms: Annotated[int, Field(strict=True, ge=100, le=2000)]


class Scroll(StrictObject):
    type: Literal["SCROLL"]
    target: Target
    direction: Literal["UP", "DOWN", "LEFT", "RIGHT"]


class Back(StrictObject):
    type: Literal["BACK"]


class Home(StrictObject):
    type: Literal["HOME"]


class OpenApp(StrictObject):
    type: Literal["OPEN_APP"]
    package: PackageName


class SearchWeb(StrictObject):
    type: Literal["SEARCH_WEB"]
    query: ShortText = Field(repr=False)


class ReadOtp(StrictObject):
    type: Literal["READ_OTP"]
    # Only a proposal; any future OTP access requires its own user consent and scope.


class Screenshot(StrictObject):
    type: Literal["SCREENSHOT"]


class SolveMath(StrictObject):
    type: Literal["SOLVE_MATH"]
    expression: ShortText = Field(repr=False)


class FindFile(StrictObject):
    type: Literal["FIND_FILE"]
    query: ShortText = Field(repr=False)


class ShareFile(StrictObject):
    type: Literal["SHARE_FILE"]
    # This opaque reference is untrusted and is not a URI or filesystem path.
    file_id: NodeId = Field(repr=False)


class Speak(StrictObject):
    type: Literal["SPEAK"]
    text: LongText = Field(repr=False)


class AskConfirm(StrictObject):
    type: Literal["ASK_CONFIRM"]
    question: ShortText = Field(repr=False)


class Wait(StrictObject):
    type: Literal["WAIT"]
    duration_ms: Annotated[int, Field(strict=True, ge=100, le=10000)]


class Done(StrictObject):
    type: Literal["DONE"]
    summary: ShortText = Field(repr=False)


class Fail(StrictObject):
    type: Literal["FAIL"]
    reason: ShortText = Field(repr=False)


Action = Annotated[Union[Tap, LongPress, DoubleTap, TypeText, Swipe, Scroll, Back, Home, OpenApp,
                         SearchWeb, ReadOtp, Screenshot, SolveMath, FindFile, ShareFile, Speak,
                         AskConfirm, Wait, Done, Fail], Field(discriminator="type")]
ACTION_ADAPTER = TypeAdapter(Action)


class ChatReply(StrictObject):
    reply: LongText = Field(repr=False)


class StepReply(StrictObject):
    action: Action = Field(repr=False)
