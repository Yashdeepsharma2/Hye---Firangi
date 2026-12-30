"""MongoDB-backed operational status; this is not a quota or access guard."""

import asyncio
import time
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.models.app_release import AppRelease

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok", "maintenance"]
    uptime_seconds: int
    maintenance: bool
    min_required_version: int | None


async def read_health_data(db: Any) -> tuple[bool, int | None]:
    """Read maintenance and minimum APK version from the latest published release."""
    # If either read fails or the request is cancelled, cancel and await the
    # sibling read too; gather() by itself leaves it running after an error.
    # Wrap driver Futures in coroutines, as required by TaskGroup.create_task.
    async def settings_read() -> Any:
        return await db["app_settings"].find_one({"_id": "global"}, {"_id": 0, "maintenance": 1})

    async def release_read() -> Any:
        return await db["app_releases"].find_one({"is_published": True},
            {"_id": 0, "version_code": 1, "version_name": 1,
             "min_required_version": 1, "is_published": 1,
             "github_release_apk_url": 1, "expected_apk_sha256": 1,
             "expected_cert_sha256": 1}, sort=[("version_code", -1)])

    async with asyncio.TaskGroup() as group:
        settings_task = group.create_task(settings_read())
        release_task = group.create_task(release_read())
    settings, release = settings_task.result(), release_task.result()
    if not isinstance(settings, dict) or type(settings.get("maintenance")) is not bool:
        raise ValueError("Invalid application settings")
    minimum = None
    if release is not None:
        if not isinstance(release, dict):
            raise ValueError("Invalid release metadata")
        minimum, version = release.get("min_required_version"), release.get("version_code")
        if (type(minimum) is not int or type(version) is not int
                or minimum < 0 or version <= 0 or minimum > version):
            raise ValueError("Invalid release metadata")
        validated = AppRelease.model_validate(release)
        if not validated.is_published:
            raise ValueError("Invalid release metadata")
        minimum = validated.min_required_version
    return settings["maintenance"], minimum


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    mongo = getattr(request.app.state, "mongo", None)
    started_at = getattr(request.app.state, "started_at", None)
    if mongo is None or mongo.db is None or not isinstance(started_at, (int, float)):
        raise HTTPException(status_code=503, detail={"code": "HEALTH_UNAVAILABLE"})
    try:
        maintenance, minimum = await asyncio.wait_for(read_health_data(mongo.db), timeout=2.0)
    except Exception:
        # Do not expose URI, document content or database exception details.
        raise HTTPException(status_code=503, detail={"code": "HEALTH_UNAVAILABLE"}) from None
    return HealthResponse(status="maintenance" if maintenance else "ok",
                          uptime_seconds=max(0, int(time.monotonic() - started_at)),
                          maintenance=maintenance, min_required_version=minimum)
