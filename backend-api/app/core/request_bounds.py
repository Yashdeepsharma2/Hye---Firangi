"""Bound the small JSON bodies parsed by current auth and integrity routes.

This is not an edge firewall or a global upload limit. Routes that do not parse
bodies are intentionally excluded, as is the separately bounded math endpoint.
New body-parsing routes must explicitly choose a suitable policy and tests.
"""
import asyncio
import json
import math

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import _request_id, _response, _STATUS_ERRORS
from app.core.logger import log_error

MAX_BODY_BYTES = 16 * 1024
MAX_BODY_CHUNKS = 1024
BODY_TIMEOUT_SECONDS = 5.0
BOUNDED_POST_PATHS = frozenset({
    "/auth/signup", "/auth/signup/verify", "/auth/signup/resend", "/auth/login",
    "/auth/session/transfer/request", "/auth/session/transfer/confirm",
    "/auth/password/reset/request", "/auth/password/reset/confirm",
    "/auth/owner/login", "/auth/owner/login/confirm", "/integrity/check",
})
BOUNDED_BODY_ROUTES = frozenset(('POST', path) for path in BOUNDED_POST_PATHS)


class _Rejected(Exception):
    def __init__(self, status: int):
        self.status = status


class _Disconnected(Exception):
    pass


def _headers(scope: Scope, *, max_bytes: int = MAX_BODY_BYTES) -> int | None:
    headers = scope.get("headers", [])
    lengths = [value for name, value in headers if name.lower() == b"content-length"]
    encodings = [value.strip().lower() for name, value in headers if name.lower() == b"content-encoding"]
    transfers = [value.strip().lower() for name, value in headers if name.lower() == b"transfer-encoding"]
    types = [value for name, value in headers if name.lower() == b"content-type"]
    # ASGI servers normally validate framing first, but reject ambiguities that
    # survive into the scope rather than guessing how an upstream parsed them.
    if (len(lengths) > 1 or len(types) > 1 or len(transfers) > 1
            or (lengths and transfers) or (transfers and transfers[0] != b"chunked")):
        raise _Rejected(400)
    if len(encodings) > 1 or (encodings and encodings[0] != b"identity"):
        raise _Rejected(415)
    if not lengths:
        return None
    value = lengths[0]
    if not value or len(value) > 10 or not value.isdigit():
        raise _Rejected(400)
    length = int(value)
    if length > max_bytes:
        raise _Rejected(413)
    return length


class _DuplicateKey(ValueError):
    pass


def _invalid_constant(_: str) -> None:
    # NaN and infinities are not JSON, although Python's decoder accepts them.
    raise _Rejected(400)


def _finite_json_float(value: str) -> float:
    # Valid JSON numeric notation such as 1e999 can overflow Python's float
    # parser even though parse_constant only sees NaN/Infinity literals.
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON number")
    return number


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKey()
        result[key] = value
    return result


def _check_duplicate_json_keys(scope: Scope, body: bytes) -> None:
    # Starlette treats an absent content type, application/json, and
    # application/*+json as JSON. Do not alter non-JSON parsing semantics.
    types = [v for k, v in scope.get("headers", []) if k.lower() == b"content-type"]
    content_type = types[0].split(b";", 1)[0].strip().lower() if types else b"application/json"
    if content_type != b"application/json" and not (content_type.startswith(b"application/") and content_type.endswith(b"+json")):
        return
    try:
        json.loads(body, object_pairs_hook=_unique_object, parse_constant=_invalid_constant,
                   parse_float=_finite_json_float)
    except _DuplicateKey:
        raise _Rejected(400) from None
    except (json.JSONDecodeError, UnicodeError):
        # FastAPI handles ordinary malformed JSON with its normal safe response.
        pass
    except (RecursionError, ValueError):
        # Excessively nested data or numbers outside the interpreter's parser bound.
        raise _Rejected(400) from None


async def _collect(receive: Receive, declared: int | None, *, max_bytes: int = MAX_BODY_BYTES,
                   max_chunks: int = MAX_BODY_CHUNKS) -> bytes:
    body = bytearray()
    chunks = 0
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            raise _Disconnected()
        if message["type"] != "http.request":
            raise _Rejected(400)
        chunks += 1
        if chunks > max_chunks:
            raise _Rejected(413)
        chunk = message.get("body", b"")
        if not isinstance(chunk, bytes):
            raise _Rejected(400)
        if len(chunk) > max_bytes - len(body):
            raise _Rejected(413)
        body.extend(chunk)
        if declared is not None and len(body) > declared:
            raise _Rejected(400)
        more_body = message.get("more_body", False)
        if type(more_body) is not bool:
            raise _Rejected(400)
        if not more_body:
            if declared is not None and len(body) != declared:
                raise _Rejected(400)
            return bytes(body)


def document_request_bounds(api) -> None:
    """Advertise middleware errors without replacing route-specific documentation."""
    from fastapi.routing import APIRoute
    errors = {
        400: "Invalid request framing or duplicate JSON keys",
        408: "Request body timed out",
        413: "Request body or fragment count exceeded its limit",
        415: "Unsupported content encoding",
    }
    for route in api.routes:
        if isinstance(route, APIRoute) and any((method, route.path) in BOUNDED_BODY_ROUTES for method in route.methods):
            for status, description in errors.items():
                route.responses.setdefault(status, {"description": description})


class RequestBoundsMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (scope["type"] != "http" or (scope["method"], scope["path"]) not in BOUNDED_BODY_ROUTES):
            await self.app(scope, receive, send)
            return
        try:
            declared = _headers(scope)
            body = await asyncio.wait_for(_collect(receive, declared), timeout=BODY_TIMEOUT_SECONDS)
            _check_duplicate_json_keys(scope, body)
        except _Disconnected:
            return
        except asyncio.TimeoutError:
            await self._reject(scope, receive, send, 408)
            return
        except _Rejected as exc:
            await self._reject(scope, receive, send, exc.status)
            return

        delivered = False
        async def bounded_receive() -> Message:
            nonlocal delivered, body
            if not delivered:
                delivered = True
                chunk, body = body, b""
                return {"type": "http.request", "body": chunk, "more_body": False}
            return await receive()
        await self.app(scope, bounded_receive, send)

    @staticmethod
    async def _reject(scope: Scope, receive: Receive, send: Send, status: int) -> None:
        code, message = _STATUS_ERRORS[status]
        request_id = _request_id(scope)
        log_error("http_error", code, status, request_id)
        await _response(status, code, message, request_id)(scope, receive, send)
