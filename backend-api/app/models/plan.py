"""Plan record and quotas. Enforcement and billing are not implemented here."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator
from typing_extensions import Annotated

from app.models.base import Identifier, MongoRecord, NonNegativeInt, PositiveInt, UTCDateTime, utc_now


class MonthlyQuotas(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    tasks: NonNegativeInt | None
    flash_lite_input_tokens: NonNegativeInt | None
    flash_lite_output_tokens: NonNegativeInt | None
    pro_input_tokens: NonNegativeInt | None
    pro_output_tokens: NonNegativeInt | None
    camera_requests: NonNegativeInt | None
    pdf_requests: NonNegativeInt | None


class Plan(MongoRecord):
    plan_id: Identifier
    display_name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    price_inr: NonNegativeInt
    billing_interval: Literal["month"]
    is_active: StrictBool
    is_public: StrictBool
    is_owner_only: StrictBool
    unlimited: StrictBool
    monthly_quotas: MonthlyQuotas
    max_steps_per_task: PositiveInt | None
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def validate_access_and_limits(self) -> "Plan":
        limits = tuple(getattr(self.monthly_quotas, name) for name in type(self.monthly_quotas).model_fields)
        if self.is_owner_only and self.is_public:
            raise ValueError("Owner-only plans must not be public")
        if self.plan_id == "owner" and (not self.is_owner_only or self.is_public or self.price_inr != 0):
            raise ValueError("The owner plan must be restricted and free")
        if self.unlimited:
            if not self.is_owner_only or self.is_public or self.price_inr != 0:
                raise ValueError("Unlimited plans must be restricted and free")
            if any(value is not None for value in limits) or self.max_steps_per_task is not None:
                raise ValueError("Unlimited plan limits must be null")
        elif any(value is None for value in limits) or self.max_steps_per_task is None:
            raise ValueError("Limited plans must define every quota and step cap")
        return self
