"""External data-store clients: Supabase (REST/GoTrue) and SQLAlchemy engine
for direct Postgres access. Both are initialised here and shared via the DI
container.
"""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_supabase_client() -> "SupabaseClient":  # type: ignore[name-defined]
    """Create and memoize a Supabase client.

    Uses the service-role key for server-side operations (bypasses RLS).
    """
    from supabase import create_client  # noqa: PLC0415 - lazy import

    settings = get_settings()
    logger.info("supabase.client.creating", url=settings.supabase_url)
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


@lru_cache
def get_supabase_anon_client() -> "SupabaseClient":  # type: ignore[name-defined]
    """Create and memoize a Supabase client with the anon (public) key.

    Used for user-facing auth operations (sign-in, sign-up, etc.).
    """
    from supabase import create_client  # noqa: PLC0415 - lazy import

    settings = get_settings()
    logger.info("supabase.anon_client.creating", url=settings.supabase_url)
    return create_client(settings.supabase_url, settings.supabase_key)


@lru_cache
def get_pg_engine() -> AsyncEngine:
    """Create an async SQLAlchemy engine.

    The asyncpg driver is used so we get true coroutine-based DB access.
    Note: create_async_engine is sync — it doesn't establish a connection.
    """
    settings = get_settings()
    async_url = settings.database_url
    logger.info("pg.engine.creating", url=async_url)
    engine = create_async_engine(
        async_url,
        echo=False,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        connect_args={"timeout": 5},
    )
    return engine
