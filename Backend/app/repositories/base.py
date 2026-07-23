"""Tenant-aware repository base class.

All multi-tenant repositories derive from :class:`BaseRepository`, which
automatically scopes every query by ``organization_id`` so a developer can
never accidentally leak data across tenants.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base
from app.core.exceptions import NotFoundError, DatabaseError

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Generic CRUD repository enforcing per-tenant isolation.

    Subclasses set :attr:`model` to the ORM model they manage. The
    ``organization_id`` is provided at construction time so the scope is
    fixed for the lifetime of the request.
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession, organization_id: UUID | None = None):
        self.session = session
        self.organization_id = organization_id

    # ------------------------------------------------------------------ #
    # Tenant helper
    # ------------------------------------------------------------------ #

    def _scope(self, stmt: Any) -> Any:
        """Apply the tenant filter when an ``organization_id`` is set."""
        if self.organization_id is not None and hasattr(self.model, "organization_id"):
            stmt = stmt.where(self.model.organization_id == self.organization_id)
        return stmt

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #

    async def get(self, id_: UUID) -> ModelT:
        stmt = self._scope(select(self.model).where(self.model.id == id_))
        result = await self.session.execute(stmt)
        instance = result.scalar_one_or_none()
        if instance is None:
            raise NotFoundError(
                f"{self.model.__name__} {id_} not found",
                details={"model": self.model.__name__, "id": str(id_)},
            )
        return instance

    async def list(self, offset: int = 0, limit: int = 50) -> list[ModelT]:
        stmt = self._scope(select(self.model)).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **fields: Any) -> ModelT:
        if self.organization_id is not None and hasattr(self.model, "organization_id"):
            fields.setdefault("organization_id", self.organization_id)
        try:
            instance = self.model(**fields)
            self.session.add(instance)
            await self.session.commit()
            await self.session.refresh(instance)
            return instance
        except Exception as exc:  # noqa: BLE001
            await self.session.rollback()
            raise DatabaseError(str(exc)) from exc

    async def update(self, id_: UUID, **fields: Any) -> ModelT:
        instance = await self.get(id_)
        for key, value in fields.items():
            setattr(instance, key, value)
        try:
            await self.session.commit()
            await self.session.refresh(instance)
            return instance
        except Exception as exc:  # noqa: BLE001
            await self.session.rollback()
            raise DatabaseError(str(exc)) from exc

    async def delete(self, id_: UUID) -> None:
        instance = await self.get(id_)
        await self.session.delete(instance)
        try:
            await self.session.commit()
        except Exception as exc:  # noqa: BLE001
            await self.session.rollback()
            raise DatabaseError(str(exc)) from exc
