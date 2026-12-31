"""Environment configuration for the Firangi API.

Secrets are represented as SecretStr and are never returned by the API. Development
can start without external accounts; production requires explicit credentials.
"""

from functools import lru_cache
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository root .env is convenient for local development. Container
# deployments should inject environment variables instead of copying this file.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "production"] = "development"
    app_name: str = "Firangi"
    # Operators must explicitly opt into the read-only catalog after validating its data.
    plan_catalog_enabled: bool = False
    mongo_uri: SecretStr = SecretStr("mongodb://127.0.0.1:27017/firangi")
    brevo_smtp_host: str = "smtp-relay.brevo.com"
    brevo_smtp_port: int = Field(default=587, ge=1, le=65535)
    brevo_smtp_user: SecretStr = SecretStr("")
    brevo_smtp_pass: SecretStr = SecretStr("")
    brevo_sender_email: str = ""
    # Explicit operator allocation, not a discovered or guaranteed provider quota.
    brevo_send_limit_per_hour: int | None = Field(default=None, ge=1, le=10000)
    brevo_send_limit_per_day: int | None = Field(default=None, ge=1, le=10000)
    gemini_api_keys: SecretStr = SecretStr("")  # Comma-separated; server-side only.
    # Explicit routing configuration for the disconnected experimental gateway.
    gemini_chat_model: str = ""
    gemini_step_model: str = ""
    app_signing_secret: SecretStr = SecretStr("")
    expected_pkg_name: str = "com.firangi.agent"
    expected_cert_sha256: str = ""
    owner_email: str = ""

    @field_validator("app_name", "brevo_smtp_host", "expected_pkg_name")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @field_validator("brevo_send_limit_per_hour", "brevo_send_limit_per_day", mode="before")
    @classmethod
    def blank_mail_budget_is_unset(cls, value: object) -> object:
        if type(value) is bool:
            raise ValueError("Invalid mail budget")
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("gemini_chat_model", "gemini_step_model")
    @classmethod
    def valid_gateway_model(cls, value: str) -> str:
        if value and not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,127}", value):
            raise ValueError("Invalid model identifier")
        return value

    @field_validator("mongo_uri")
    @classmethod
    def valid_mongo_uri(cls, value: SecretStr) -> SecretStr:
        uri = value.get_secret_value().strip()
        if not uri.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("must use mongodb:// or mongodb+srv://")
        # Avoid including the URI (which may contain credentials) in errors.
        try:
            parsed = urlsplit(uri)
            if not parsed.netloc or not parsed.hostname:
                raise ValueError("missing host")
        except ValueError:
            raise ValueError("must include a valid MongoDB host") from None
        return SecretStr(uri)

    @field_validator("expected_cert_sha256")
    @classmethod
    def valid_cert_hash(cls, value: str) -> str:
        value = value.strip().replace(":", "").lower()
        if value and (len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value)):
            raise ValueError("must be a SHA-256 hex digest")
        return value

    @model_validator(mode="after")
    def production_settings_required(self) -> "Settings":
        if (self.brevo_send_limit_per_hour is not None and self.brevo_send_limit_per_day is not None
                and self.brevo_send_limit_per_hour > self.brevo_send_limit_per_day):
            raise ValueError("Mail hourly budget cannot exceed daily budget")
        if self.app_env != "production":
            return self
        missing = []
        if "mongo_uri" not in self.model_fields_set:
            missing.append("MONGO_URI")
        for name in ("brevo_smtp_user", "brevo_smtp_pass", "gemini_api_keys", "app_signing_secret"):
            if not getattr(self, name).get_secret_value().strip():
                missing.append(name.upper())
        for name in ("brevo_sender_email", "owner_email", "expected_cert_sha256"):
            if not getattr(self, name).strip():
                missing.append(name.upper())
        for name in ("brevo_send_limit_per_hour", "brevo_send_limit_per_day"):
            if getattr(self, name) is None:
                missing.append(name.upper())
        if missing:
            raise ValueError("production requires: " + ", ".join(missing))
        if len(self.app_signing_secret.get_secret_value().strip()) < 32:
            raise ValueError("APP_SIGNING_SECRET must be at least 32 characters in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
