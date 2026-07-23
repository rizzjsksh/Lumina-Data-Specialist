"""Reports router."""

from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import Page, ReportCreate, ReportOut

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get(
    "",
    response_model=Envelope[Page[ReportOut]],
    summary="List reports for the caller's organization",
)
async def list_reports(session: DBSession, principal: PrincipalDep) -> Envelope[Page[ReportOut]]:
    return Envelope(
        data=Page(items=[], total=0),
        message="List reports not yet implemented.",
    )


@router.post(
    "",
    response_model=Envelope[ReportOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a draft report",
)
async def create_report(
    payload: ReportCreate, session: DBSession, principal: PrincipalDep
) -> Envelope[ReportOut]:
    return Envelope(message="Create report not yet implemented.")


@router.get(
    "/{report_id}",
    response_model=Envelope[ReportOut],
    summary="Fetch a single report",
)
async def get_report(
    report_id: UUID, session: DBSession, principal: PrincipalDep
) -> Envelope[ReportOut]:
    return Envelope(message="Get report not yet implemented.")
