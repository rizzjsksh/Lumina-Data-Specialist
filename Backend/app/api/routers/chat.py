"""Chat router — sessions and message dispatch to the AI agent."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.api.dependencies import DBSession
from app.auth.dependencies import PrincipalDep
from app.core.responses import Envelope
from app.schemas.schemas import ChatSessionOut, Page

router = APIRouter(prefix="/chat", tags=["chat"])


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, description="User message to the agent")


class SendMessageResponse(BaseModel):
    answer: str
    session_id: UUID


@router.get(
    "/sessions",
    response_model=Envelope[Page[ChatSessionOut]],
    summary="List chat sessions for the caller",
)
async def list_sessions(
    session: DBSession, principal: PrincipalDep
) -> Envelope[Page[ChatSessionOut]]:
    """Return the caller's chat sessions. Implementation pending."""
    return Envelope(
        data=Page(items=[], total=0),
        message="List sessions not yet implemented.",
    )


@router.post(
    "/sessions",
    response_model=Envelope[ChatSessionOut],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new chat session",
)
async def create_session(
    session: DBSession, principal: PrincipalDep
) -> Envelope[ChatSessionOut]:
    """Open a new conversation. Implementation pending."""
    return Envelope(message="Create session not yet implemented.")


@router.post(
    "/sessions/{session_id}/messages",
    response_model=Envelope[SendMessageResponse],
    summary="Send a message to the agent",
)
async def send_message(
    session_id: UUID,
    payload: SendMessageRequest,
    session: DBSession,
    principal: PrincipalDep,
) -> Envelope[SendMessageResponse]:
    """Dispatch a new message and return the agent's reply.

    Implementation pending — will hand off to ``agents.data_agent.run_agent``.
    """
    return Envelope(
        data=SendMessageResponse(answer="(placeholder)", session_id=session_id),
        message="Agent dispatch not yet implemented.",
    )
