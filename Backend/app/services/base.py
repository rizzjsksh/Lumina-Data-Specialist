"""Shared service base.

Services encapsulate business logic and orchestrate one or more
repositories. They receive repositories or sessions at construction so they
are trivially testable with mocks.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


class BaseService:
    """Base for all domain services.

    Concrete services take a DB ``session`` and an optional ``organization_id``
    so they can construct tenant-scoped repositories internally.
    """

    def __init__(self, session: AsyncSession, organization_id: UUID | None = None):
        self.session = session
        self.organization_id = organization_id
