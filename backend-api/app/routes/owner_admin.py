"""Owner-only router; every route on this router requires a fresh owner session."""
from fastapi import APIRouter, Depends, Response

from app.core.owner_session import require_active_owner

router = APIRouter(prefix="/owner", tags=["owner"], dependencies=[Depends(require_active_owner)])


@router.get("/session")
async def owner_session(response: Response) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return {"active": True}
