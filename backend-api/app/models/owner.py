"""Owner configuration storage record; it is not an authorization decision."""

from typing import ClassVar, Literal

from pydantic import Field, StrictBool, model_validator

from app.models.base import Email, MongoRecord, NonNegativeInt, PasswordHash, SessionId, UTCDateTime, utc_now


class Owner(MongoRecord):
    _mongo_sensitive_fields: ClassVar[tuple[str, ...]] = ("password_hash", "active_session_id")
    id: Literal["primary"] = Field(default="primary", alias="_id", repr=False)
    email: Email = Field(repr=False)
    password_hash: PasswordHash = Field(repr=False, exclude=True)
    alert_email: Email = Field(repr=False)
    is_owner: StrictBool
    unlimited_quota: StrictBool
    email_2fa_enabled: StrictBool = False
    session_version: NonNegativeInt = 0
    active_session_id: SessionId | None = Field(default=None, repr=False, exclude=True)
    session_expires_at: UTCDateTime | None = None
    session_last_activity_at: UTCDateTime | None = None
    owner_otp_generation: NonNegativeInt = 0
    owner_otp_sent_at: UTCDateTime | None = None
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def validate_owner_flag(self) -> "Owner":
        if not self.is_owner:
            raise ValueError("Owner record must have is_owner=true")
        return self
