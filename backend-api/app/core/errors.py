"""Safe structured HTTP errors and per-request correlation identifiers."""

import re
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logger import log_error

_STATUS_ERRORS = {
    400: ("BAD_REQUEST", "The request could not be processed."),
    401: ("UNAUTHORIZED", "Authentication is required."),
    403: ("FORBIDDEN", "Access is not allowed."),
    404: ("NOT_FOUND", "The requested resource was not found."),
    405: ("METHOD_NOT_ALLOWED", "This method is not allowed."),
    408: ("REQUEST_TIMEOUT", "The request took too long."),
    409: ("CONFLICT", "The request conflicts with the current state."),
    413: ("REQUEST_TOO_LARGE", "The request is too large."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "The request format is not supported."),
    422: ("INVALID_REQUEST", "The request contains invalid data."),
    429: ("RATE_LIMITED", "Too many requests. Please try again later."),
    503: ("SERVICE_UNAVAILABLE", "The service is temporarily unavailable."),
}
_DETAIL_ERRORS = {
    (403, "INVALID_APP_INTEGRITY"): ("INVALID_APP_INTEGRITY", "The app integrity report was rejected."),
    (503, "AGENT_GUARDS_UNAVAILABLE"): ("AGENT_GUARDS_UNAVAILABLE", "Agent service is not available."),
    (503, "INTEGRITY_UNAVAILABLE"): ("INTEGRITY_UNAVAILABLE", "The service is temporarily unavailable."),
    (401, "INVALID_ACCESS_TOKEN"): ("INVALID_ACCESS_TOKEN", "Authentication is required."),
    (401, "SESSION_REVOKED"): ("SESSION_REVOKED", "The session is no longer active."),
    (503, "LOGOUT_UNAVAILABLE"): ("LOGOUT_UNAVAILABLE", "The service is temporarily unavailable."),
    (503, "SESSION_CHECK_UNAVAILABLE"): ("SESSION_CHECK_UNAVAILABLE", "The service is temporarily unavailable."),
    (401, "INVALID_CREDENTIALS"): ("INVALID_CREDENTIALS", "Invalid email or password."),
    (400, "INVALID_OWNER_OTP"): ("INVALID_OWNER_OTP", "The verification code is invalid or expired."),
    (400, "INVALID_RESET_OTP"): ("INVALID_RESET_OTP", "The verification code is invalid or expired."),
    (400, "INVALID_TRANSFER_OTP"): ("INVALID_TRANSFER_OTP", "The verification code is invalid or expired."),
    (400, "INVALID_SIGNUP_OTP"): ("INVALID_SIGNUP_OTP", "The verification code is invalid or expired."),
    (400, "INVALID_RATE_LIMIT_INPUT"): ("INVALID_RATE_LIMIT_INPUT", "The request contains invalid data."),
    (429, "RATE_LIMITED"): _STATUS_ERRORS[429],
    (503, "RATE_LIMIT_UNAVAILABLE"): ("RATE_LIMIT_UNAVAILABLE", "The service is temporarily unavailable."),
    (503, "HEALTH_UNAVAILABLE"): ("HEALTH_UNAVAILABLE", "Health status is temporarily unavailable."),
}


def _request_id(scope: Scope) -> str:
    state = scope.setdefault("state", {})
    value = state.get("request_id")
    try:
        parsed = uuid.UUID(value) if isinstance(value, str) else None
        if parsed is not None and parsed.version == 4 and str(parsed) == value:
            return value
    except ValueError:
        pass
    value = str(uuid.uuid4())
    state["request_id"] = value
    return value


def _safe_headers(headers: dict[str, str] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for name, value in (headers or {}).items():
        if not isinstance(name, str) or not isinstance(value, str):
            continue
        key = name.lower()
        if key == "retry-after" and value.isascii() and value.isdigit() and len(value) <= 6:
            result["Retry-After"] = value
        elif key == "allow" and re.fullmatch(r"[A-Z, ]{1,100}", value):
            result["Allow"] = value
        elif key == "cache-control" and value == "no-store":
            result["Cache-Control"] = "no-store"
        elif key == "www-authenticate" and value == "Bearer":
            result["WWW-Authenticate"] = value
    return result


def _response(status: int, code: str, message: str, request_id: str,
              headers: dict[str, str] | None = None) -> JSONResponse:
    safe_headers = _safe_headers(headers)
    safe_headers["X-Request-ID"] = request_id
    return JSONResponse(status_code=status, headers=safe_headers,
                        content={"error": {"code": code, "message": message, "request_id": request_id}})


def register_error_handlers(api: FastAPI) -> None:
    @api.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = _request_id(request.scope)
        fallback = _STATUS_ERRORS.get(exc.status_code, ("HTTP_ERROR", "The request could not be processed."))
        candidate = exc.detail.get("code") if isinstance(exc.detail, dict) else None
        code, message = _DETAIL_ERRORS.get((exc.status_code, candidate), fallback) if isinstance(candidate, str) else fallback
        log_error("http_error", code, exc.status_code, request_id)
        return _response(exc.status_code, code, message, request_id, exc.headers)

    @api.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = _request_id(request.scope)
        code, message = _STATUS_ERRORS[422]
        log_error("validation_error", code, 422, request_id)
        return _response(422, code, message, request_id)


class SafeErrorMiddleware:
    """Generate request IDs and prevent unhandled exception text reaching clients/logs."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # Always generate our own ID rather than trusting an inbound header.
        scope.setdefault("state", {})["request_id"] = str(uuid.uuid4())
        request_id = _request_id(scope)
        response_started = False

        async def send_with_id(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                # This API handles credentials and sensitive account data. Do not
                # permit endpoint/proxy-facing response headers to make any route
                # cacheable, including handled and unhandled error responses.
                headers = [(key, value) for key, value in message.get("headers", [])
                           if key.lower() not in (b"x-request-id", b"cache-control", b"pragma")]
                headers.extend([(b"x-request-id", request_id.encode("ascii")),
                                (b"cache-control", b"no-store"), (b"pragma", b"no-cache")])
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            log_error("unhandled_error", "INTERNAL_ERROR", 500, request_id)
            if response_started:
                # A partial response cannot be replaced. Raise only a sanitized
                # exception so the server can terminate the broken stream.
                raise RuntimeError("Response failed after it started") from None
            response = _response(500, "INTERNAL_ERROR", "An unexpected error occurred.", request_id)
            await response(scope, receive, send_with_id)
