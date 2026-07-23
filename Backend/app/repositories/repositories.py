"""Concrete repositories for each domain entity."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    ChatMessage,
    ChatSession,
    File,
    Organization,
    Report,
    User,
)
from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    model = Organization

    def __init__(self, session: AsyncSession):
        # Organizations are not tenant-scoped (they *are* the tenant).
        super().__init__(session, organization_id=None)

    async def get_by_slug(self, slug: str) -> Organization | None:
        from sqlalchemy import select
        stmt = select(Organization).where(Organization.slug == slug)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class UserRepository(BaseRepository[User]):
    model = User


class ChatSessionRepository(BaseRepository[ChatSession]):
    model = ChatSession


class ChatMessageRepository(BaseRepository[ChatMessage]):
    model = ChatMessage


class FileRepository(BaseRepository[File]):
    model = File


class ReportRepository(BaseRepository[Report]):
    model = Report
