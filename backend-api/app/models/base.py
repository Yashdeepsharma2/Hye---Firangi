"""Shared MongoDB model types; these are storage records, not public DTOs."""

import uuid
from datetime import datetime, timezone
from typing import Annotated, ClassVar, Literal, get_args

from bson import ObjectId
from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_serializer

from app.core.email import canonical_email


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc)


def _uuid4(value: str) -> str:
    try:
        parsed = uuid.UUID(value)
        if parsed.version != 4 or str(parsed) != value:
            raise ValueError
    except (ValueError, AttributeError):
        raise ValueError("Expected a canonical UUID v4") from None
    return value


PhoneLabel = Literal["My phone", "Android phone", "Android tablet", "Other phone"]
PHONE_LABELS = frozenset(get_args(PhoneLabel))


Email = Annotated[str, StringConstraints(min_length=3, max_length=254), AfterValidator(canonical_email)]
UTCDateTime = Annotated[AwareDatetime, AfterValidator(_as_utc)]
NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")]
Sha256Hex = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
PasswordHash = Annotated[str, StringConstraints(min_length=20, max_length=512, pattern=r"^\$argon2id\$v=19\$")]
SessionId = Annotated[str, AfterValidator(_uuid4)]


class MongoRecord(BaseModel):
    """Strict record. Do not use its dump as an API response or authorization input."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True, arbitrary_types_allowed=True,
                              hide_input_in_errors=True, str_strip_whitespace=True,
                              validate_assignment=True)
    id: ObjectId | str | None = Field(default=None, alias="_id", repr=False)
    _mongo_sensitive_fields: ClassVar[tuple[str, ...]] = ()

    @field_serializer("id", when_used="json")
    def _serialize_id(self, value: ObjectId | str | None) -> str | None:
        return str(value) if value is not None else None

    def to_mongo(self) -> dict:
        """Revalidate and serialize for storage, restoring protected fields deliberately."""
        candidate = self.model_dump(mode="python", by_alias=True)
        for field_name in self._mongo_sensitive_fields:
            candidate[field_name] = getattr(self, field_name)
        # Revalidate nested mutations as well as models created without validation.
        validated = type(self).model_validate(candidate)
        data = validated.model_dump(mode="python", by_alias=True)
        if validated.id is None:
            data.pop("_id", None)
        for field_name in self._mongo_sensitive_fields:
            data[field_name] = getattr(validated, field_name)
        return data
