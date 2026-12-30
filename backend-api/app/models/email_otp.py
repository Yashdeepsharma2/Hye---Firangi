"""OTP storage record. Expiry and attempts must also be enforced by routes."""

from typing import Annotated, ClassVar, Literal

from pydantic import Field, StringConstraints, model_validator

from app.models.base import Email, MongoRecord, NonNegativeInt, PositiveInt, SessionId, Sha256Hex, UTCDateTime, utc_now


class EmailOTP(MongoRecord):
    _mongo_sensitive_fields: ClassVar[tuple[str, ...]] = ("otp_hash", "bound_session_id", "owner_credential_binding")
    email: Email = Field(repr=False)
    purpose: Literal["signup", "password_reset", "session_transfer", "owner_2fa"]
    user_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")] | None = Field(default=None, repr=False)
    signup_generation: NonNegativeInt = 0
    owner_generation: PositiveInt | None = None
    owner_session_version: NonNegativeInt | None = None
    owner_credential_binding: Sha256Hex | None = Field(default=None, repr=False, exclude=True)
    reset_generation: PositiveInt | None = None
    transfer_generation: PositiveInt | None = None
    bound_session_version: PositiveInt | None = None
    bound_session_id: SessionId | None = Field(default=None, repr=False, exclude=True)
    otp_hash: Sha256Hex = Field(repr=False, exclude=True)
    attempts: Annotated[int, Field(strict=True, ge=0, le=5)] = 0
    created_at: UTCDateTime = Field(default_factory=utc_now)
    expires_at: UTCDateTime
    used_at: UTCDateTime | None = None

    @model_validator(mode="after")
    def validate_expiry(self) -> "EmailOTP":
        if self.expires_at <= self.created_at:
            raise ValueError("OTP expiry must be later than creation")
        return self
