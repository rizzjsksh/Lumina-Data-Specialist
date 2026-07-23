"""Dashboard router — aggregated metrics for the caller's organization."""

from fastapi import APIRouter

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "/summary",
    response_model=Envelope[DashboardSummary],
    summary="Aggregated counts for the organization dashboard",
)
async def dashboard_summary(
    session: DBSession, principal: PrincipalDep
) -> Envelope[DashboardSummary]:
    """Return counters for sessions, files, reports, and users.

    Implementation pending — returns zeros until the aggregation service is
    wired in.
    """
    return Envelope(
        data=DashboardSummary(
            organization_id=principal.organization_id,
            total_sessions=0,
            total_files=0,
            total_reports=0,
            total_users=0,
        ),
        message="Dashboard aggregation not yet implemented.",
    )
