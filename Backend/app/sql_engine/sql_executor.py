"""SQL Executor — runs validated SQL through the appropriate connector.

The executor is intentionally thin: all safety checks happen in the
validator, all plan generation happens upstream. Its only jobs are:

1. Get a connection from the connector's pooled engine
2. Execute the query with a row limit
3. Materialise columns + rows into the standard result container
4. Return timing metadata for the optimizer / UI
"""

from __future__ import annotations

import time
from typing import Any

from app.core.exceptions import DatabaseError
from app.core.logging import get_logger
from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.types import TabularResult

logger = get_logger(__name__)


class SQLExecutor:
    """Execute a single read-only query via the given connector."""

    def __init__(
        self,
        connector: BaseConnector,
        *,
        default_max_rows: int = 1000,
    ) -> None:
        self._connector = connector
        self._default_max_rows = default_max_rows

    async def run(
        self,
        sql: str,
        *,
        max_rows: int | None = None,
    ) -> TabularResult:
        """Execute ``sql`` and return a :class:`TabularResult`."""
        limit = max_rows or self._default_max_rows
        started = time.perf_counter()

        try:
            result = await self._connector.execute_query(sql, max_rows=limit)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "sql.executor.query_failed", sql=sql[:200], error=str(exc)
            )
            raise DatabaseError(f"SQL execution failed: {exc}") from exc

        elapsed = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "sql.executor.executed",
            sql=sql[:200],
            rows=result.row_count,
            elapsed_ms=elapsed,
        )
        return result