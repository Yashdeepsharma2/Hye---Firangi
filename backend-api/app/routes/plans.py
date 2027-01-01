"""Read-only plan catalog; no purchase or entitlement actions."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.core.active_session import ActiveSession, SessionRevoked, require_active_session
from app.core.rate_limiter import enforce_rate_limit
from app.core.security import InvalidAccessToken
from app.services.plan_catalog import CatalogUnavailable

router = APIRouter(tags=["plans"])


class PublicPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    plan_id: str
    name: str
    price_inr: int = Field(ge=0, le=1_000_000_000)
    billing_interval: Literal["month"]


class PublicCatalog(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    plans: list[PublicPlan] = Field(max_length=50)
    purchase_available: Literal[False] = False
    quota_enforced: Literal[False] = False


@router.get("/plans", response_model=PublicCatalog)
async def list_plans(request: Request, session: ActiveSession = Depends(require_active_session)) -> PublicCatalog:
    await enforce_rate_limit(request, "catalog", email=session.email)
    service = getattr(request.app.state, "plan_catalog", None)
    if not request.app.state.plan_catalog_enabled or service is None:
        raise HTTPException(status_code=503)
    try:
        records = await service.list_public(session)
        return PublicCatalog(plans=[PublicPlan(**plan) for plan in records])
    except SessionRevoked:
        raise HTTPException(status_code=401, detail={"code": "SESSION_REVOKED"}, headers={"WWW-Authenticate": "Bearer"}) from None
    except InvalidAccessToken:
        raise HTTPException(status_code=401, detail={"code": "INVALID_ACCESS_TOKEN"}, headers={"WWW-Authenticate": "Bearer"}) from None
    except CatalogUnavailable:
        raise HTTPException(status_code=503) from None
