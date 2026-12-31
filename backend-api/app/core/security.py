"""Security primitives; full authentication and authorization remain future work.

Signed access tokens do not themselves prove that a session remains active.
User routes must explicitly use the active-session dependency for database checks.
Keep the signing secret server-side and never log secrets.
"""

import hashlib
import hmac
import json
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from pymongo.write_concern import WriteConcern

from app.db.mongo import normalize_email

_PASSWORD_HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
_ISSUER = "firangi-api"
_AUDIENCE = "firangi-app"
_MAX_TOKEN_LIFETIME = 24 * 60 * 60
_NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


class InvalidAccessToken(ValueError):
    """An access token is invalid, expired, or has invalid claims."""


def _secret_bytes(secret: str | bytes) -> bytes:
    if not isinstance(secret, (str, bytes)):
        raise ValueError("A signing secret of at least 32 bytes is required")
    key = secret.encode("utf-8") if isinstance(secret, str) else secret
    if len(key.strip()) < 32:
        raise ValueError("A signing secret of at least 32 bytes is required")
    return key


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password or len(password.encode("utf-8")) > 1024:
        raise ValueError("Password must be non-empty and at most 1024 bytes")
    return _PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    if not isinstance(password, str) or not isinstance(password_hash, str):
        return False
    if not password or len(password.encode("utf-8")) > 1024 or len(password_hash) > 512:
        return False
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    try:
        return _PASSWORD_HASHER.check_needs_rehash(password_hash)
    except (InvalidHashError, TypeError):
        return True


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_verification_value(value: str, *, secret: str | bytes, purpose: str, subject: str) -> str:
    """Key an OTP/code hash by server secret and bind it to purpose and subject."""
    if not all(isinstance(item, str) and 0 < len(item.encode("utf-8")) <= 1024
               for item in (value, purpose, subject)):
        raise ValueError("Value, purpose, and subject must be non-empty strings")
    payload = json.dumps(["firangi-verification-v1", purpose, subject, value],
                         ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(_secret_bytes(secret), payload, hashlib.sha256).hexdigest()


def verify_verification_value(value: str, stored_digest: str, *, secret: str | bytes,
                              purpose: str, subject: str) -> bool:
    if not isinstance(stored_digest, str) or not _DIGEST_RE.fullmatch(stored_digest):
        return False
    try:
        candidate = hash_verification_value(value, secret=secret, purpose=purpose, subject=subject)
    except ValueError:
        return False
    return hmac.compare_digest(candidate, stored_digest)


def new_session_id() -> str:
    return str(uuid.uuid4())


def _valid_session_id(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
        return parsed.version == 4 and str(parsed) == value
    except (ValueError, AttributeError):
        return False


def _claims_valid(claims: dict[str, Any]) -> bool:
    email = claims.get("email")
    version = claims.get("session_version")
    iat, nbf, exp = claims.get("iat"), claims.get("nbf"), claims.get("exp")
    return (
        isinstance(email, str) and 3 <= len(email) <= 254 and "@" in email
        and email == normalize_email(email)
        and claims.get("role") in ("user", "owner")
        and _valid_session_id(claims.get("session_id"))
        and type(version) is int and version >= 1
        and all(type(x) is int for x in (iat, nbf, exp))
        and iat <= nbf < exp and exp - iat <= _MAX_TOKEN_LIFETIME
        and claims.get("token_type") == "access"
    )


def create_access_token(*, email: str, role: Literal["user", "owner"], session_id: str,
                        session_version: int, secret: str | bytes, ttl_seconds: int = 3600) -> str:
    if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= _MAX_TOKEN_LIFETIME:
        raise ValueError("Invalid token lifetime")
    now = int(datetime.now(timezone.utc).timestamp())
    claims = {"email": normalize_email(email) if isinstance(email, str) else email,
              "role": role, "session_id": session_id, "session_version": session_version,
              "iat": now, "nbf": now, "exp": now + ttl_seconds,
              "iss": _ISSUER, "aud": _AUDIENCE, "token_type": "access"}
    if not _claims_valid(claims):
        raise ValueError("Invalid access-token claims")
    return jwt.encode(claims, _secret_bytes(secret), algorithm="HS256")


def verify_access_token(token: str, *, secret: str | bytes) -> dict[str, Any]:
    key = _secret_bytes(secret)  # Configuration errors must not be mistaken for token errors.
    if not isinstance(token, str) or len(token) > 8192:
        raise InvalidAccessToken("Invalid access token")
    try:
        claims = jwt.decode(
            token, key, algorithms=["HS256"], audience=_AUDIENCE, issuer=_ISSUER,
            options={"require": ["email", "role", "session_id", "session_version", "iat", "nbf",
                                 "exp", "iss", "aud", "token_type"]},
        )
        if not _claims_valid(claims):
            raise InvalidAccessToken("Invalid access token")
        return claims
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise InvalidAccessToken("Invalid access token") from None


async def issue_nonce(db: Any, *, ttl_seconds: int = 60) -> str:
    """Issue a random nonce; only its SHA-256 digest is stored."""
    if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 300:
        raise ValueError("Nonce TTL must be between 1 and 300 seconds")
    nonce = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    result = await db["security_nonces"].with_options(write_concern=WriteConcern("majority")).insert_one({
        "_id": hashlib.sha256(nonce.encode("ascii")).hexdigest(),
        "created_at": now,
        "expires_at": now + timedelta(seconds=ttl_seconds),
    })
    if not result.acknowledged:
        raise RuntimeError("Nonce issuance unavailable")
    return nonce


async def consume_nonce(db: Any, nonce: str) -> bool:
    """Atomically consume an unexpired nonce once, even with concurrent requests."""
    if not isinstance(nonce, str) or not _NONCE_RE.fullmatch(nonce):
        return False
    digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
    result = await db["security_nonces"].with_options(write_concern=WriteConcern("majority")).find_one_and_delete({
        "_id": digest, "expires_at": {"$gt": datetime.now(timezone.utc)},
    })
    return result is not None
