"""Purchase ledger storage record; no plaintext activation codes are stored here."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.models.base import Email, Identifier, MongoRecord, NonNegativeInt, UTCDateTime, utc_now


class PlanOrder(MongoRecord):
    order_id: Identifier
    user_email: Email = Field(repr=False)
    buyer_name: Annotated[str, StringConstraints(min_length=1, max_length=100)] = Field(repr=False)
    buyer_mobile: Annotated[str, StringConstraints(pattern=r"^\+?[0-9]{7,15}$")] = Field(repr=False)
    plan_id: Identifier
    amount_inr: NonNegativeInt
    utr: Annotated[str, StringConstraints(min_length=4, max_length=64, pattern=r"^[a-zA-Z0-9-]+$")] = Field(repr=False)
    status: Literal["PENDING", "APPROVED", "REJECTED"] = "PENDING"
    purchased_at: UTCDateTime = Field(default_factory=utc_now)
    approved_at: UTCDateTime | None = None
    activated_at: UTCDateTime | None = None
    expires_at: UTCDateTime | None = None
    activation_code_id: Identifier | None = None
    rejection_reason: Annotated[str, StringConstraints(max_length=500)] | None = None
