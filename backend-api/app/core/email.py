"""Canonical email validation shared by storage, lookup and seed code."""

from email_validator import EmailNotValidError, validate_email


def canonical_email(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Invalid email address")
    try:
        return validate_email(value.strip(), check_deliverability=False, allow_smtputf8=False).normalized.lower()
    except EmailNotValidError:
        raise ValueError("Invalid email address") from None
