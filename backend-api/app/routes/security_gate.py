"""Authenticated, rate-limited metadata check; not proof of an official app."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from app.core.active_session import ActiveSession, require_active_session
from app.core.rate_limiter import enforce_rate_limit
from app.models.integrity import IntegrityChallenge, IntegrityEvidence, IntegrityResult
from app.services.integrity_check import IntegrityRejected, IntegrityUnavailable

router = APIRouter(prefix="/integrity", tags=["integrity"])


@router.post("/challenge", response_model=IntegrityChallenge, status_code=status.HTTP_201_CREATED)
async def integrity_challenge(request: Request, response: Response,
                              session: ActiveSession = Depends(require_active_session)) -> IntegrityChallenge:
    await enforce_rate_limit(request, "integrity_challenge", email=session.email)
    service = getattr(request.app.state, "integrity_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={"code": "INTEGRITY_UNAVAILABLE"})
    try:
        nonce = await service.challenge(session)
    except IntegrityUnavailable:
        raise HTTPException(status_code=503, detail={"code": "INTEGRITY_UNAVAILABLE"}) from None
    response.headers["Cache-Control"] = "no-store"
    return IntegrityChallenge(nonce=nonce)


@router.post("/check", response_model=IntegrityResult)
async def integrity_check(data: IntegrityEvidence, request: Request, response: Response,
                          session: ActiveSession = Depends(require_active_session)) -> IntegrityResult:
    await enforce_rate_limit(request, "integrity_check", email=session.email)
    service = getattr(request.app.state, "integrity_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={"code": "INTEGRITY_UNAVAILABLE"})
    try:
        await service.check(session, data)
    except IntegrityRejected:
        raise HTTPException(status_code=403, detail={"code": "INVALID_APP_INTEGRITY"}) from None
    except IntegrityUnavailable:
        raise HTTPException(status_code=503, detail={"code": "INTEGRITY_UNAVAILABLE"}) from None
    response.headers["Cache-Control"] = "no-store"
    return IntegrityResult()
