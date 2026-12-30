"""User storage record. Server-owned fields must never be trusted from clients."""

from typing import Annotated, ClassVar

from pydantic import Field, StrictBool, StringConstraints, model_validator

from app.models.base import Email, Identifier, MongoRecord, NonNegativeInt, PasswordHash, PhoneLabel, SessionId, UTCDateTime, utc_now


class User(MongoRecord):
    _mongo_sensitive_fields: ClassVar[tuple[str, ...]] = ("password_hash", "active_session_id")
    name: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    age: Annotated[int, Field(strict=True, ge=1, le=120)]
    mobile: Annotated[str, StringConstraints(pattern=r"^\+?[0-9]{7,15}$")] = Field(repr=False)
    email: Email = Field(repr=False)
    password_hash: PasswordHash = Field(repr=False, exclude=True)
    language_pref: Annotated[str, StringConstraints(min_length=2, max_length=20)] = "en"
    email_verified: StrictBool = False
    is_banned: StrictBool = False
    active_session_id: SessionId | None = Field(default=None, repr=False, exclude=True)
    session_version: NonNegativeInt = 0
    session_expires_at: UTCDateTime | None = None
    session_last_activity_at: UTCDateTime | None = None
    session_started_at: UTCDateTime | None = None
    session_phone_label: PhoneLabel | None = None
    unverified_expires_at: UTCDateTime | None = None
    signup_otp_generation: NonNegativeInt = 0
    signup_otp_sent_at: UTCDateTime | None = None
    reset_otp_generation: NonNegativeInt = 0
    reset_otp_sent_at: UTCDateTime | None = None
    transfer_otp_generation: NonNegativeInt = 0
    transfer_otp_sent_at: UTCDateTime | None = None
    last_seen_at: UTCDateTime | None = None
    plan_id: Identifier | None = None
    plan_expires_at: UTCDateTime | None = None
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def validate_session(self) -> "User":
        if self.active_session_id is not None and self.session_version < 1:
            raise ValueError("An active session requires a positive session version")
        if self.unverified_expires_at is not None:
            if self.email_verified or self.unverified_expires_at <= self.created_at:
                raise ValueError("Unverified expiry requires an unverified account and a future date")
        if self.plan_id == "owner":
            raise ValueError("Owner access is not a standard user plan")
        return self
