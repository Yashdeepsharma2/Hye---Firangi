"""Untrusted client evidence. A matching report is not an attestation."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$", min_length=64, max_length=64, strict=True)]


class IntegrityEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    nonce: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{43}$", min_length=43, max_length=43, strict=True)] = Field(repr=False)
    package_name: Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$", max_length=200)]
    version_code: Annotated[int, Field(strict=True, gt=0, le=2**31 - 1)]
    apk_sha256: Digest = Field(repr=False)
    cert_sha256: Digest = Field(repr=False)
    dex_sha256: Digest = Field(repr=False)
    debuggable: StrictBool
    debugger_detected: StrictBool
    instrumentation_detected: StrictBool
    native_available: StrictBool


class IntegrityChallenge(BaseModel):
    nonce: str = Field(repr=False)
    expires_in: Literal[90] = 90


class IntegrityResult(BaseModel):
    status: Literal["metadata_match_unverified"] = "metadata_match_unverified"
    attested: Literal[False] = False
