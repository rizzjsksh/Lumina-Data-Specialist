"""Health & version endpoints, unauthenticated.

These are the surface area that ops/load-balancers probe to confirm the
process is alive and to discover its version.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from app.core.config import get_settings
from app.core.responses import Envelope
from app.schemas.schemas import HealthResponse, VersionResponse

router = APIRouter(tags=["meta"])


@router.get("/", include_in_schema=False)
async def root():
    return JSONResponse({"message": "Lumina Data Specialist API", "docs": "/docs"})


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse("app/static/favicon.ico", media_type="image/x-icon")


@router.get(
    "/health",
    response_model=Envelope[HealthResponse],
    summary="Liveness probe",
)
async def health() -> Envelope[HealthResponse]:
    settings = get_settings()
    return Envelope(
        data=HealthResponse(
            version=settings.app_version,
            environment=settings.app_env,
        )
    )


@router.get(
    "/version",
    response_model=Envelope[VersionResponse],
    summary="Build version",
)
async def version() -> Envelope[VersionResponse]:
    settings = get_settings()
    return Envelope(
        data=VersionResponse(
            name=settings.app_name,
            version=settings.app_version,
        )
    )
