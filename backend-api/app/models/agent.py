"""Bounded text-only contracts. No client can select model, keys or authorize execution."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.core.safe_text import ensure_safe_unicode

UserText = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=4000)]
Observation = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=500)]


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)
    # Explicit external-processing consent, not an integrity or billing authorization.
    external_processing_consent: Literal[True]
    language: Literal["en", "hi", "hinglish"]

    @field_validator("*", mode="before")
    @classmethod
    def check_text_boundaries(cls, value: object) -> object:
        if isinstance(value, str):
            return ensure_safe_unicode(value)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    ensure_safe_unicode(item)
        return value

    @field_validator("external_processing_consent", mode="before")
    @classmethod
    def explicit_consent(cls, value: object) -> bool:
        if type(value) is not bool or value is not True:
            raise ValueError("External processing must be explicitly confirmed")
        return True


class ChatRequest(AgentRequest):
    message: UserText = Field(repr=False)


class StepRequest(AgentRequest):
    task: UserText = Field(repr=False)
    observations: Annotated[list[Observation], Field(max_length=12)] = Field(repr=False)
