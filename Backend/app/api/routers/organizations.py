"""Organizations router — tenant CRUD."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import OrganizationCreate, OrganizationOut, Page
from app.services.services import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get(
    "",
    response_model=Envelope[Page[OrganizationOut]],
    summary="List organizations (admin scope)",
)
async def list_organizations(
    session: DBSession, principal: PrincipalDep
) -> Envelope[Page[OrganizationOut]]:
    """Return every organization the caller may see.

    Implementation pending — placeholder envelope.
    """
    return Envelope(
        data=Page(items=[], total=0),
        message="List organizations not yet implemented.",
    )


@router.post(
    "",
    response_model=Envelope[OrganizationOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization/tenant",
)
async def create_organization(
    payload: OrganizationCreate, session: DBSession, principal: PrincipalDep
) -> Envelope[OrganizationOut]:
    """Provision a new tenant. Implementation pending."""
    return Envelope(message="Create organization not yet implemented.")


@router.get(
    "/{org_id}",
    response_model=Envelope[OrganizationOut],
    summary="Fetch one organization",
)
async def get_organization(
    org_id: UUID, session: DBSession, principal: PrincipalDep
) -> Envelope[OrganizationOut]:
    """Return a single tenant by id. Implementation pending."""
    return Envelope(message="Get organization not yet implemented.")


@router.delete(
    "/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an organization",
    response_class=Response,
)
async def delete_organization(
    org_id: UUID, session: DBSession, principal: PrincipalDep
) -> Response:
    """Soft-delete an organization. Implementation pending."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)
