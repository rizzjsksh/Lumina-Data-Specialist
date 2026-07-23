"""Reusable FastAPI dependency factories.

Centralising these here keeps router modules thin and makes swapping
implementations trivial.
"""

from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.auth.dependencies import Principal, PrincipalDep

DBSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentPrincipal = PrincipalDep


def tenant_service_factory(service_cls: type):
    """Build a FastAPI dependency that wires a tenant-scoped service.

    Usage::

        @router.get("/")
        async def list_reports(
            svc: Annotated[ReportService, Depends(tenant_service_factory(ReportService))],
            principal: Principal = Depends(get_current_principal),
        ):
            ...
    """

    async def _factory(
        session: DBSession,
        principal: CurrentPrincipal,
    ):
        return service_cls(session, organization_id=principal.organization_id)

    return _factory


def org_id_from_principal(principal: CurrentPrincipal) -> UUID:
    """Convenience dependency yielding just the caller's organization id."""
    return principal.organization_id
