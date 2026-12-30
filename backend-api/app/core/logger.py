"""Minimal structured application logging with a strict data allowlist.

This formatter discards message text, exceptions and unrecognized extras. It
protects logs emitted through this logger only, not web-server/proxy logs or
third-party loggers. Never log request bodies, tokens, OTPs or credentials.
"""

import json
import logging
import sys
import uuid
from datetime import datetime, timezone

EVENTS = frozenset({"http_error", "validation_error", "unhandled_error", "session_cleanup_failed"})
ERROR_CODES = frozenset({
    "BAD_REQUEST", "INVALID_REQUEST", "UNAUTHORIZED", "FORBIDDEN", "NOT_FOUND",
    "METHOD_NOT_ALLOWED", "CONFLICT", "REQUEST_TIMEOUT", "REQUEST_TOO_LARGE", "UNSUPPORTED_MEDIA_TYPE", "RATE_LIMITED", "RATE_LIMIT_UNAVAILABLE",
    "INVALID_RATE_LIMIT_INPUT", "HEALTH_UNAVAILABLE", "SERVICE_UNAVAILABLE",
    "INVALID_APP_INTEGRITY", "INTEGRITY_UNAVAILABLE", "INVALID_ACCESS_TOKEN", "SESSION_REVOKED", "SESSION_CHECK_UNAVAILABLE", "LOGOUT_UNAVAILABLE",
    "SESSION_CLEANUP_UNAVAILABLE", "INVALID_OWNER_OTP", "INVALID_RESET_OTP", "INTERNAL_ERROR", "HTTP_ERROR",
})


def _valid_request_id(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
        return parsed.version == 4 and str(parsed) == value
    except ValueError:
        return False


class SafeJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        event = getattr(record, "event", None)
        code = getattr(record, "error_code", None)
        status = getattr(record, "status_code", None)
        request_id = getattr(record, "request_id", None)
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname if record.levelname in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"} else "INFO",
            "event": event if isinstance(event, str) and event in EVENTS else "other",
        }
        if isinstance(code, str) and code in ERROR_CODES:
            payload["error_code"] = code
        if type(status) is int and 100 <= status <= 599:
            payload["status_code"] = status
        if _valid_request_id(request_id):
            payload["request_id"] = request_id
        # Deliberately omit record.getMessage(), args, exception text and all
        # other fields, including nested metadata. Redaction is by omission.
        return json.dumps(payload, ensure_ascii=True, separators=(",", ":"))


def get_logger() -> logging.Logger:
    logger = logging.getLogger("firangi")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not any(getattr(handler, "_firangi_safe", False) for handler in logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(SafeJsonFormatter())
        handler._firangi_safe = True
        logger.addHandler(handler)
    return logger


def log_error(event: str, code: str, status: int, request_id: str) -> None:
    get_logger().warning("", extra={"event": event, "error_code": code,
                                     "status_code": status, "request_id": request_id})
