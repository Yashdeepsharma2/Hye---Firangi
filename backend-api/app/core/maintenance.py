"""Per-request production maintenance gate, not an in-flight cancellation barrier."""
import asyncio
from typing import Any

from pymongo import ReadPreference
from pymongo.read_concern import ReadConcern
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import _request_id, _response, _STATUS_ERRORS

# Exact method and path, never a prefix. Logout remains authenticated and permits
# users to revoke a session during an outage. Health does not imply readiness.
EXEMPT_HTTP_ROUTES = frozenset({
    ("GET", "/health"),
    ("POST", "/auth/logout"),
    ("POST", "/owner/logout"),
})
READ_TIMEOUT_SECONDS = 2.0


async def read_maintenance(db: Any) -> bool:
    """Read a validated flag from the primary at majority read concern.

    Exceptions, missing documents and invalid values are not an allow decision.
    The time limit is local cancellation, not proof the server stopped its read.
    """
    async def query() -> Any:
        collection = db["app_settings"].with_options(
            read_preference=ReadPreference.PRIMARY, read_concern=ReadConcern("majority"))
        return await collection.find_one({"_id": "global"}, {"_id": 0, "maintenance": 1},
                                         max_time_ms=1500)

    data = await asyncio.wait_for(query(), timeout=READ_TIMEOUT_SECONDS)
    if not isinstance(data, dict) or type(data.get("maintenance")) is not bool:
        raise ValueError("Invalid maintenance state")
    return data["maintenance"]


class MaintenancePolicyMiddleware:
    def __init__(self, app: ASGIApp, *, enabled: bool):
        self.app, self.enabled = app, enabled

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (not self.enabled or scope["type"] != "http"
                or (scope.get("method"), scope.get("path")) in EXEMPT_HTTP_ROUTES):
            await self.app(scope, receive, send)
            return
        try:
            mongo = getattr(scope["app"].state, "mongo", None)
            db = getattr(mongo, "db", None)
            if db is None or await read_maintenance(db):
                raise ValueError("Maintenance unavailable")
        except Exception:
            # Neither invalid state nor an uncertain read may silently allow work.
            # Do not include DB details, request bodies or exception text.
            code, message = _STATUS_ERRORS[503]
            response = _response(503, code, message, _request_id(scope))
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
