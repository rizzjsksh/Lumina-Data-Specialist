"""Lightweight dependency-injection container.

Rather than pulling in a full DI framework we use a small typed container that
owns long-lived singletons (DB clients, LLM, Supabase, etc.). FastAPI
dependencies resolve these via ``get_container``.

Lifecycle is driven by ``app.core.lifespan``.
"""

from __future__ import annotations

from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)


class Container:
    """Holds application-scoped singletons.

    Components are initialised lazily and registered as attributes so they can
    be type-checked by IDEs and mypy.
    """

    def __init__(self) -> None:
        self._instances: dict[str, Any] = {}
        self._started: bool = False

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    async def startup(self) -> None:
        """Initialise long-lived resources.

        Registration is instant — actual Supabase/DB connections are created
        lazily on first access to keep startup under 100 ms.
        """
        if self._started:
            return
        self._started = True
        logger.info("container.started")

    async def shutdown(self) -> None:
        """Release resources gracefully."""
        if not self._started:
            return

        pg_engine = self._instances.get("pg_engine")
        if pg_engine is not None:
            await pg_engine.dispose()

        self._instances.clear()
        self._started = False
        logger.info("container.stopped")

    # ------------------------------------------------------------------ #
    # Lazy accessors
    # ------------------------------------------------------------------ #

    def _get_or_create(self, key: str, factory) -> Any:
        if key not in self._instances:
            self._instances[key] = factory()
        return self._instances[key]

    @property
    def supabase(self) -> Any:
        from app.database.clients import get_supabase_client
        return self._get_or_create("supabase", get_supabase_client)

    @property
    def supabase_anon(self) -> Any:
        from app.database.clients import get_supabase_anon_client
        return self._get_or_create("supabase_anon", get_supabase_anon_client)

    @property
    def pg_engine(self) -> Any:
        from app.database.clients import get_pg_engine
        return self._get_or_create("pg_engine", get_pg_engine)


# Module-level singleton.
container = Container()
