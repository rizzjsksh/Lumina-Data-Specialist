"""Async database session handling for request-scoped units of work.

FastAPI dependencies should call :func:`get_db_session` to obtain an
``AsyncSession`` that is automatically closed when the request ends.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.container import container
from app.core.logging import get_logger

logger = get_logger(__name__)

_session_factory: async_sessionmaker | None = None


def _get_session_factory() -> async_sessionmaker:
    global _session_factory
    if _session_factory is None:
        engine = container.pg_engine
        _session_factory = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield a per-request async DB session."""
    session_factory = _get_session_factory()
    async with session_factory() as session:
        try:
            yield session
        except Exception:  # noqa: BLE001
            await session.rollback()
            raise
        finally:
            await session.close()
