"""Estimated usage/cost record; it must not contain prompts or private content."""

from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from app.models.base import Email, Identifier, MongoRecord, NonNegativeInt, UTCDateTime, utc_now


class TaskLog(MongoRecord):
    user_email: Email = Field(repr=False)
    plan_id: Identifier
    model: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    input_tokens: NonNegativeInt
    output_tokens: NonNegativeInt
    thinking_tokens: NonNegativeInt = 0
    estimated_cost_inr: Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]
    latency_ms: NonNegativeInt
    task_id: Identifier | None = None
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def validate_thinking_tokens(self) -> "TaskLog":
        if self.thinking_tokens > self.output_tokens:
            raise ValueError("Thinking tokens must be included in output tokens")
        return self
