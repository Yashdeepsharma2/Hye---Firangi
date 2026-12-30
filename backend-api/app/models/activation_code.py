"""Email-locked activation-code storage record; never stores the plaintext code."""

from typing import ClassVar, Literal

from pydantic import Field, model_validator

from app.models.base import Email, Identifier, MongoRecord, Sha256Hex, UTCDateTime, utc_now


class ActivationCode(MongoRecord):
    _mongo_sensitive_fields: ClassVar[tuple[str, ...]] = ("code_hash",)
    code_hash: Sha256Hex = Field(repr=False, exclude=True)
    buyer_email: Email = Field(repr=False)
    order_id: Identifier
    plan_id: Identifier
    status: Literal["UNUSED", "REDEEMED", "REVOKED", "EXPIRED"] = "UNUSED"
    created_at: UTCDateTime = Field(default_factory=utc_now)
    expires_at: UTCDateTime | None = None
    redeemed_at: UTCDateTime | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "ActivationCode":
        if self.expires_at is not None and self.expires_at <= self.created_at:
            raise ValueError("Code expiry must be later than creation")
        if (self.status == "REDEEMED") != (self.redeemed_at is not None):
            raise ValueError("Redeemed status and timestamp must agree")
        return self
