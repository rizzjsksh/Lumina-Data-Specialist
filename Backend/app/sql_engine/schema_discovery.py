"""Schema Discovery with TTL caching and auto-refresh.

:class:`SchemaDiscovery` wraps each :class:`BaseConnector` and memoises the
returned :class:`SchemaInfo` for a configurable ``ttl_seconds``. The cache is
per ``database_id`` so multiple tenants coexisting in the same process don't
cross-pollute.
"""

from __future__ import annotations

import time
from typing import Any

from app.core.logging import get_logger
from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.types import SchemaInfo

logger = get_logger(__name__)

# Default to 5 minutes — schema rarely changes mid-request.
_DEFAULT_TTL = 300


class SchemaDiscovery:
    """Cached schema discovery service.

    Usage::

        discovery = SchemaDiscovery(connector)
        schema = await discovery.get_schema("my_db")
    """

    def __init__(
        self,
        connector: BaseConnector,
        *,
        ttl_seconds: int = _DEFAULT_TTL,
    ) -> None:
        self._connector = connector
        self._ttl = ttl_seconds
        # database_id -> (SchemaInfo, expiry_epoch)
        self._cache: dict[str, tuple[SchemaInfo, float]] = {}

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def get_schema(self, database_id: str, *, force_refresh: bool = False) -> SchemaInfo:
        """Return cached schema or re-discover it when stale."""
        cached = self._cache.get(database_id)
        if cached is not None and not force_refresh and cached[1] > time.time():
            logger.debug("schema.cache.hit", database_id=database_id)
            return cached[0]

        logger.info("schema.discovery.start", database_id=database_id,
                    provider=self._connector.provider.value)
        schema = await self._connector.discover_schema(database_id)
        self._cache[database_id] = (schema, time.time() + self._ttl)
        logger.info(
            "schema.discovery.complete", database_id=database_id,
            tables=len(schema.tables), provider=schema.provider.value,
        )
        return schema

    def invalidate(self, database_id: str | None = None) -> None:
        """Drop cached metadata for one database (or everything)."""
        if database_id is None:
            self._cache.clear()
        else:
            self._cache.pop(database_id, None)

    # ------------------------------------------------------------------ #
    # Convenience lookups used by the planner + generator
    # ------------------------------------------------------------------ #

    async def resolve_table(self, database_id: str, name: str):
        """Find a table by name from cache or discovery."""
        schema = await self.get_schema(database_id)
        return schema.find_table(name)

    async def list_tables(self, database_id: str):
        schema = await self.get_schema(database_id)
        return schema.tables