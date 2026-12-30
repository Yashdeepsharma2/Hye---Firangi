"""Owner-only router; every route on this router requires a fresh owner session."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.owner_session import ActiveOwner, require_active_owner
from app.core.active_session import SessionRevoked
from app.core.security import InvalidAccessToken
from app.services.owner_logout import OwnerLogoutUnavailable

router = APIRouter(prefix="/owner", tags=["owner"], dependencies=[Depends(require_active_owner)])


@router.get("/session")
async def owner_session(response: Response) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return {"active": True}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response,
             responses={401: {"description": "Invalid or revoked session"},
                        503: {"description": "Logout unavailable"}})
async def owner_logout(request: Request, owner: ActiveOwner = Depends(require_active_owner)) -> Response:
    service = getattr(request.app.state, "owner_logout_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={"code": "LOGOUT_UNAVAILABLE"})
    try:
        await service.logout(owner)
    except SessionRevoked:
        raise HTTPException(status_code=401, detail={"code": "SESSION_REVOKED"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except InvalidAccessToken:
        raise HTTPException(status_code=401, detail={"code": "INVALID_ACCESS_TOKEN"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except OwnerLogoutUnavailable:
        raise HTTPException(status_code=503, detail={"code": "LOGOUT_UNAVAILABLE"}) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT,
                    headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
