"""Pure date comparison for synthetic examples; no scheduler or entitlement changes."""
from datetime import datetime, timedelta
from enum import Enum


class ExpiryPreview(str, Enum):
    ACTIVE = "active"
    REMINDER_WINDOW = "reminder_window"
    EXPIRED = "expired"
    UNKNOWN = "unknown"


def _utc(value: object) -> bool:
    try:
        return type(value) is datetime and value.utcoffset() == timedelta(0)
    except Exception:
        return False


def compare_expiry(expiry: object, now: object, reminder_days: object) -> ExpiryPreview:
    """Calculate a label only; caller supplies both clock and plan state.

    Unknown dates are never interpreted as active, and the result must not
    authorize usage, trigger delivery, or update an entitlement.
    """
    if not _utc(expiry) or not _utc(now) or type(reminder_days) is not int or not 1 <= reminder_days <= 30:
        return ExpiryPreview.UNKNOWN
    try:
        if expiry <= now:
            return ExpiryPreview.EXPIRED
        if expiry - now <= timedelta(days=reminder_days):
            return ExpiryPreview.REMINDER_WINDOW
        return ExpiryPreview.ACTIVE
    except Exception:
        return ExpiryPreview.UNKNOWN
