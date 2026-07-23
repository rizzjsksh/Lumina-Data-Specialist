"""Service layer stubs.

Each service is a thin placeholder that owns the business logic for one
domain. Methods are intentionally minimal — they will be fleshed out once the
product logic is specced.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.passwords import hash_password
from app.auth.tokens import create_access_token, create_refresh_token
from app.core.exceptions import AuthenticationError, NotFoundError, TenantContextError
from app.models.models import Organization, User
from app.repositories.repositories import (
    ChatSessionRepository,
    FileRepository,
    OrganizationRepository,
    ReportRepository,
    UserRepository,
)
from app.services.base import BaseService


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #


class AuthService(BaseService):
    """Handles login, token issuance, and credential verification."""

    async def login(self, email: str, password: str) -> tuple[str, str]:
        # NOTE: Database lookup is placeholder until queries are implemented.
        raise NotImplementedError("Wiring of UserRepository.getBy_email pending.")

    async def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        organization_id: UUID,
    ) -> User:
        repo = UserRepository(self.session, organization_id)
        return await repo.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            organization_id=organization_id,
        )

    def issue_tokens(self, user: User, organization: Organization) -> tuple[str, str]:
        access = create_access_token(user.id, organization.id, user.role)
        refresh = create_refresh_token(user.id, organization.id)
        return access, refresh


# --------------------------------------------------------------------------- #
# Chat (delegates to the agent layer)
# --------------------------------------------------------------------------- #


class ChatService(BaseService):
    """Coordinates chat sessions and dispatches messages to the AI agent.

    Delegates to the hierarchical multi-agent supervisor in
    ``app.agents.graph`` via the backward-compatible ``run_agent`` launcher
    exported from ``app.agents.data_agent``.
    """

    async def create_session(self, user_id: UUID, title: str):
        repo = ChatSessionRepository(self.session, self.organization_id)
        return await repo.create(user_id=user_id, title=title)

    async def list_sessions(self, user_id: UUID):
        repo = ChatSessionRepository(self.session, self.organization_id)
        return await repo.list()

    async def send_message(
        self,
        *,
        session_id: UUID,
        content: str,
        user_id: UUID,
    ) -> str:
        """Dispatch a user message to the supervisor agent.

        Returns the agent's final answer text. Per the multi-tenant design,
        ``organization_id`` is sourced from this service (already tenant-scoped
        at the DI boundary), so the supervisor's ModelRouter can pick the
        tenant's configured LLM.
        """
        from app.agents.data_agent import run_agent

        if self.organization_id is None:
            raise TenantContextError("ChatService requires an organization context.")

        return await run_agent(
            message=content,
            organization_id=self.organization_id,
            user_id=user_id,
            session_id=session_id,
        )


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #


class ReportService(BaseService):
    """Creates, lists, and persists analysis reports."""

    async def create(self, user_id: UUID, title: str):
        repo = ReportRepository(self.session, self.organization_id)
        return await repo.create(user_id=user_id, title=title)

    async def list(self):
        repo = ReportRepository(self.session, self.organization_id)
        return await repo.list()

    async def get(self, report_id: UUID):
        repo = ReportRepository(self.session, self.organization_id)
        return await repo.get(report_id)


# --------------------------------------------------------------------------- #
# Files
# --------------------------------------------------------------------------- #


class FileService(BaseService):
    """Handles file uploads and metadata persistence."""

    async def list(self):
        repo = FileRepository(self.session, self.organization_id)
        return await repo.list()

    async def get(self, file_id: UUID):
        repo = FileRepository(self.session, self.organization_id)
        return await repo.get(file_id)


# --------------------------------------------------------------------------- #
# Organizations
# --------------------------------------------------------------------------- #


class OrganizationService(BaseService):
    """Tenant management — organization CRUD and plan assignment."""

    async def create(self, *, name: str, slug: str, plan: str = "free") -> Organization:
        repo = OrganizationRepository(self.session)
        return await repo.create(name=name, slug=slug, plan=plan)

    async def list(self):
        repo = OrganizationRepository(self.session)
        return await repo.list()

    async def get(self, org_id: UUID) -> Organization:
        repo = OrganizationRepository(self.session)
        return await repo.get(org_id)


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #


class DashboardService(BaseService):
    """Aggregates counts for the organisation dashboard."""

    async def summary(self) -> dict:
        # Real implementation will hit each repository's count helpers.
        return {
            "total_sessions": 0,
            "total_files": 0,
            "total_reports": 0,
            "total_users": 0,
        }
