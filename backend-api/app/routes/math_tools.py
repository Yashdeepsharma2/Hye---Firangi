"""Bounded authenticated calculations, independent of the disabled agent/provider."""
import asyncio
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, ValidationError

from app.core.active_session import ActiveSession, require_active_session
from app.core.rate_limiter import enforce_rate_limit
from app.core.request_bounds import _collect, _Disconnected, _finite_json_float, _headers, _Rejected
from app.services import study_math

router = APIRouter(prefix="/tools", tags=["tools"])
_MAX_BODY = 2048
_BODY_TIMEOUT = 5.0
Number = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=20)]
Expression = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=160)]


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)
    language: Literal["en", "hi"]


class _Arithmetic(_Base):
    kind: Literal["arithmetic"]
    expression: Expression = Field(repr=False)


class _Linear(_Base):
    kind: Literal["linear"]
    a: Number = Field(repr=False)
    b: Number = Field(repr=False)
    c: Number = Field(repr=False)


class _Percentage(_Base):
    kind: Literal["percentage"]
    part: Number = Field(repr=False)
    whole: Number = Field(repr=False)


class _Gst(_Base):
    kind: Literal["gst"]
    amount: Number = Field(repr=False)
    rate_percent: Number = Field(repr=False)
    inclusive: bool


class _Emi(_Base):
    kind: Literal["emi"]
    principal: Number = Field(repr=False)
    annual_rate_percent: Number = Field(repr=False)
    months: Annotated[int, Field(strict=True, ge=1, le=360)]


_REQUEST = TypeAdapter(Annotated[_Arithmetic | _Linear | _Percentage | _Gst | _Emi, Field(discriminator="kind")])


class MathResponse(BaseModel):
    """Result for the requested bounded calculation, never an agent response."""
    answer: str
    steps: list[str]
    spoken_text: str
    notice: str | None
    approximate: bool


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def _invalid_constant(_: str) -> None:
    raise ValueError("Invalid constant")


async def _read_payload(request: Request) -> object:
    types = request.headers.getlist("content-type")
    if len(types) > 1:
        raise HTTPException(status_code=400)
    if not types or types[0].split(";", 1)[0].strip().lower() != "application/json":
        raise HTTPException(status_code=415)
    try:
        # The same framing checks as auth requests, but with a tighter byte cap.
        declared = _headers(request.scope, max_bytes=_MAX_BODY)
        data = await _collect(request.receive, declared, max_bytes=_MAX_BODY)
    except _Rejected as exc:
        raise HTTPException(status_code=exc.status) from None
    except _Disconnected:
        # A disconnected client cannot receive the response; never calculate.
        raise HTTPException(status_code=400) from None
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_invalid_constant, parse_float=_finite_json_float)
    except (ValueError, UnicodeError, RecursionError):
        raise HTTPException(status_code=400) from None


@router.post("/math", response_model=MathResponse, openapi_extra={
    # Bodies are streamed manually to bound allocation and reject duplicate keys.
    # Explicit inline schemas keep OpenAPI clients usable without bypassing that path.
    "requestBody": {"required": True, "content": {"application/json": {"schema": {
        "oneOf": [model.model_json_schema() for model in (_Arithmetic, _Linear, _Percentage, _Gst, _Emi)],
        "discriminator": {"propertyName": "kind"},
    }}}},
}, responses={400: {"description": "Invalid JSON or unsupported calculation"},
              401: {"description": "Invalid or revoked user session"},
              408: {"description": "Request body timed out"},
              413: {"description": "Request body too large"},
              415: {"description": "Unsupported content type or encoding"},
              422: {"description": "Invalid request schema"},
              429: {"description": "Rate limit exceeded"},
              503: {"description": "Session or rate limiter unavailable"}})
async def calculate(request: Request, response: Response,
                    session: ActiveSession = Depends(require_active_session)) -> dict:
    """Restricted calculator, not a model call, paid-plan entitlement or financial advice."""
    await enforce_rate_limit(request, "math", email=session.email)
    try:
        raw = await asyncio.wait_for(_read_payload(request), timeout=_BODY_TIMEOUT)
        item = _REQUEST.validate_python(raw)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=408) from None
    except ValidationError:
        raise HTTPException(status_code=422) from None
    try:
        if isinstance(item, _Arithmetic):
            result = study_math.arithmetic(item.expression, language=item.language)
        elif isinstance(item, _Linear):
            result = study_math.linear_equation(item.a, item.b, item.c, language=item.language)
        elif isinstance(item, _Percentage):
            result = study_math.percentage(item.part, item.whole, language=item.language)
        elif isinstance(item, _Gst):
            result = study_math.gst(item.amount, item.rate_percent, inclusive=item.inclusive, language=item.language)
        else:
            result = study_math.emi(item.principal, item.annual_rate_percent, item.months, language=item.language)
    except study_math.MathUnavailable:
        raise HTTPException(status_code=400) from None
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    notice = None
    if item.kind in ("gst", "emi"):
        notice = ("केवल अनुमान; यह वित्तीय या कर सलाह नहीं है।" if item.language == "hi"
                  else "Estimates only; not financial or tax advice.")
    return {"answer": result.answer, "steps": list(result.steps), "spoken_text": result.spoken_text,
            "approximate": result.approximate, "notice": notice}
