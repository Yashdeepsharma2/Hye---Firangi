"""Public auth request/response schemas; server-owned account fields are excluded."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints, field_validator

from app.models.base import Email, PhoneLabel


class SignupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = Field(repr=False)
    age: Annotated[int, Field(strict=True, ge=1, le=120)]
    mobile: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9]{7,15}$")] = Field(repr=False)
    email: Email = Field(repr=False)
    password: SecretStr = Field(repr=False)
    language_pref: Annotated[str, StringConstraints(pattern=r"^[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*$", max_length=20)] = "en"

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Invalid name")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        try:
            size = len(password.encode("utf-8"))
        except UnicodeError:
            raise ValueError("Invalid password encoding") from None
        if len(password.strip()) < 12 or size > 1024:
            raise ValueError("Password must be at least 12 characters and at most 1024 bytes")
        return value


class SignupAccepted(BaseModel):
    message: str = "If eligible, a verification code may be sent."


class SignupVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: Email = Field(repr=False)
    otp: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$", strict=True)] = Field(repr=False)
    phone_label: PhoneLabel = "My phone"


class SignupVerificationResponse(BaseModel):
    access_token: str = Field(repr=False)
    token_type: str = "bearer"
    expires_in: int = 3600


class SignupResendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: Email = Field(repr=False)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: Email = Field(repr=False)
    password: SecretStr = Field(repr=False)
    phone_label: PhoneLabel = "My phone"

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        text = value.get_secret_value()
        try:
            size = len(text.encode("utf-8"))
        except UnicodeError:
            raise ValueError("Invalid password encoding") from None
        if not text or size > 1024:
            raise ValueError("Invalid password")
        return value


class TransferStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: Email = Field(repr=False)
    password: SecretStr = Field(repr=False)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        return LoginRequest.validate_password(value)


class TransferConfirmRequest(TransferStartRequest):
    otp: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$", strict=True)] = Field(repr=False)
    phone_label: PhoneLabel = "My phone"


class PasswordResetRequest(SignupResendRequest):
    pass


class PasswordResetConfirmRequest(SignupResendRequest):
    otp: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$", strict=True)] = Field(repr=False)
    new_password: SecretStr = Field(repr=False)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        return SignupRequest.validate_password(value)


class OwnerLoginRequest(TransferStartRequest):
    pass


class OwnerLoginConfirmRequest(OwnerLoginRequest):
    otp: Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$", strict=True)] = Field(repr=False)


class OwnerTokenResponse(BaseModel):
    access_token: str = Field(repr=False)
    token_type: str = "bearer"
    expires_in: int = 900
