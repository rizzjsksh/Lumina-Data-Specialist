"""Tools router — catalog of agent tools available to the AI."""

from fastapi import APIRouter

from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import ToolInfo
from app.tools.tools import list_tools

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get(
    "",
    response_model=Envelope[list[ToolInfo]],
    summary="List all available agent tools",
)
async def list_available_tools(principal: PrincipalDep) -> Envelope[list[ToolInfo]]:
    """Return metadata for every tool registered in the toolkit."""
    items = [ToolInfo(**t) for t in list_tools()]
    return Envelope(data=items)
