"""Authenticated fail-closed route placeholders; intentionally never read input or call a model."""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.active_session import ActiveSession, require_active_session
from app.core.rate_limiter import enforce_rate_limit

router = APIRouter(prefix="/agent", tags=["agent"])


async def _unavailable(request: Request, session: ActiveSession) -> None:
    # Rate limit is not a quota. A matching client-reported integrity check is
    # not attestation and cannot satisfy this missing authorization boundary.
    await enforce_rate_limit(request, "agent", email=session.email)
    raise HTTPException(status_code=503, detail={"code": "AGENT_GUARDS_UNAVAILABLE"},
                        headers={"Cache-Control": "no-store"})


@router.post("/chat", responses={503: {"description": "Agent guard infrastructure is unavailable"}})
async def chat(request: Request, session: ActiveSession = Depends(require_active_session)) -> None:
    await _unavailable(request, session)


@router.post("/step", responses={503: {"description": "Agent guard infrastructure is unavailable"}})
async def step(request: Request, session: ActiveSession = Depends(require_active_session)) -> None:
    await _unavailable(request, session)
