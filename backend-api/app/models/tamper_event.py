"""Integrity-event record. Treat account/IP information as sensitive."""

import ipaddress
from typing import Annotated

from pydantic import Field, StringConstraints, field_validator

from app.models.base import Email, MongoRecord, NonNegativeInt, Sha256Hex, UTCDateTime, utc_now


class TamperEvent(MongoRecord):
    user_email: Email | None = Field(default=None, repr=False)
    ip: str | None = Field(default=None, repr=False)
    reason: Annotated[str, StringConstraints(min_length=1, max_length=200)] = Field(repr=False)
    app_version: Annotated[str, StringConstraints(min_length=1, max_length=50)] | None = None
    subject_digest: Sha256Hex | None = Field(default=None, repr=False)
    version_code: NonNegativeInt | None = None
    expires_at: UTCDateTime | None = None
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @field_validator("ip")
    @classmethod
    def validate_ip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            raise ValueError("Invalid IP address") from None
