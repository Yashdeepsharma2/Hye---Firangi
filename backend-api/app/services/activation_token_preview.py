"""Isolated token primitives only. Not issuance, storage, authorization or redemption.

Do not issue these tokens to users: transactional single-use consumption, expiry,
verified account authorization, abuse limits and reliable delivery do not exist.
"""
from dataclasses import dataclass, field
import json
import re
import secrets
from uuid import UUID

from app.core.email import canonical_email
from app.core.security import hash_verification_value, verify_verification_value

_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z")
_PURPOSE = "plan-activation-preview-v1"


def _subject(email: object, order_id: object) -> str:
    if not isinstance(email, str) or len(email) > 254 or type(order_id) is not UUID or order_id.version != 4:
        raise ValueError("Invalid activation context")
    try:
        normalized = canonical_email(email)
    except (ValueError, UnicodeError):
        raise ValueError("Invalid activation context") from None
    return json.dumps([normalized, str(order_id)], ensure_ascii=True, separators=(",", ":"))


@dataclass(frozen=True, repr=False)
class PreviewToken:
    token: str = field(repr=False)
    digest: str = field(repr=False)


def issue_preview_token(*, email: str, order_id: UUID, key: str | bytes) -> PreviewToken:
    """Generate one random token and keyed digest; only for synthetic experiments."""
    subject = _subject(email, order_id)
    token = secrets.token_urlsafe(32)
    return PreviewToken(token, hash_verification_value(token, secret=key, purpose=_PURPOSE, subject=subject))


def matches_preview_token(token: object, digest: object, *, email: object, order_id: object, key: str | bytes) -> bool:
    if not isinstance(token, str) or not _TOKEN.fullmatch(token) or not isinstance(digest, str):
        return False
    try:
        return verify_verification_value(token, digest, secret=key, purpose=_PURPOSE, subject=_subject(email, order_id))
    except (ValueError, UnicodeError):
        return False
