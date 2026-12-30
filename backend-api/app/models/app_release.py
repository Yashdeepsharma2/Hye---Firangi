"""Release metadata; drafts are not official APKs and must not be served as such."""

from typing import Annotated
from urllib.parse import urlsplit

from pydantic import Field, StrictBool, StringConstraints, field_validator, model_validator

from app.models.base import MongoRecord, NonNegativeInt, Sha256Hex, UTCDateTime, utc_now


class AppRelease(MongoRecord):
    version_code: NonNegativeInt
    version_name: Annotated[str, StringConstraints(min_length=1, max_length=50)]
    min_required_version: NonNegativeInt = 0
    is_published: StrictBool = False
    github_release_apk_url: str | None = None
    expected_apk_sha256: Sha256Hex | None = None
    expected_cert_sha256: Sha256Hex | None = None
    expected_dex_sha256: Sha256Hex | None = None
    release_notes: Annotated[str, StringConstraints(max_length=5000)] = ""
    created_at: UTCDateTime = Field(default_factory=utc_now)

    @field_validator("github_release_apk_url")
    @classmethod
    def validate_release_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            parsed = urlsplit(value)
            if (len(value) > 2048 or parsed.scheme != "https" or parsed.hostname != "github.com"
                    or parsed.port not in (None, 443) or parsed.username or parsed.password
                    or "/releases/download/" not in parsed.path or not parsed.path.lower().endswith(".apk")
                    or any(char.isspace() for char in value)):
                raise ValueError
        except ValueError:
            raise ValueError("Expected an HTTPS GitHub Releases APK URL") from None
        return value

    @model_validator(mode="after")
    def validate_published_release(self) -> "AppRelease":
        if self.min_required_version > self.version_code:
            raise ValueError("Minimum version cannot exceed release version")
        if self.is_published and (self.version_code == 0 or not self.github_release_apk_url
                                  or not self.expected_apk_sha256 or not self.expected_cert_sha256):
            raise ValueError("Published releases require version, APK URL and hashes")
        return self
