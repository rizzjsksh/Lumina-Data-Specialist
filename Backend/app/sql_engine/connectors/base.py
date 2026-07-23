"""Base connector contract shared by every database adapter.

Each adapter (Postgres, MySQL, etc.) inherits BaseConnector and implements
the async discovery + execution methods. The contract is small so new providers
are trivial to add.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.sql_engine.types import DatabaseProvider, SchemaInfo, TabularResult


class BaseConnector(ABC):
    """Async connector for a single database provider.

    ``provider`` identifies which :class:`DatabaseProvider` this handles.
    Subclasses must populate ``provider`` as a class attribute.
    """

    provider: DatabaseProvider

    def __init__(self, connection_config: dict[str, Any] | None = None) -> None:
        self.connection_config = connection_config or {}

    # ------------------------------------------------------------------ #
    # Abstract interface
    # ------------------------------------------------------------------ #

    @abstractmethod
    async def discover_schema(self, database_id: str) -> SchemaInfo:
        """Return the full table/column metadata for ``database_id``."""
        ...

    @abstractmethod
    async def execute_query(
        self, sql: str, *, max_rows: int = 1000
    ) -> TabularResult:
        """Run a read-only query and return a :class:`TabularResult`."""
        ...

    # ------------------------------------------------------------------ #
    # Shared helpers
    # ------------------------------------------------------------------ #

    async def health(self) -> dict[str, Any]:
        """Return a simple health probe: {healthy: bool, latency_ms: float}."""
        import time

        started = time.perf_counter()
        try:
            await self.test_connection()
            return {
                "healthy": True,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        except Exception as exc:  # noqa: BLE001
            return {"healthy": False, "error": str(exc)}

    async def test_connection(self) -> bool:
        """Default ping — subclasses may override for CHEAP checks."""
        return True