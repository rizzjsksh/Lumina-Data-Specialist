"""SQL Tool — delegates to the SQL Intelligence Engine (SQLEngine).

Category: database · Capabilities: sql_query, read_data
"""

from __future__ import annotations

from pydantic import Field

from app.tools.base import ToolInput, ToolOutput
from app.tools.adapters._placeholder import PlaceholderTool
from app.sql_engine.engine import get_sql_engine
from app.sql_engine.types import SQLRequest
from uuid import UUID


class SQLInput(PlaceholderTool.input_schema):  # type: ignore[misc]
    # Inherit and override fields for direct SQL execution path
    natural_language: str = Field(
        ..., description="What the user wants to know in plain English."
    )
    database_id: str = Field(default="main_dataset", description="Target dataset name.")
    max_rows: int = Field(default=1000, ge=1, le=100_000)


class SQLTool(PlaceholderTool):
    tool_id = "sql_tool"
    name = "SQL Tool"
    description = (
        "Execute read-only SQL queries against the tenant warehouse via the "
        "SQL Intelligence Engine (planner -> generator -> validator -> executor -> interpreter)."
    )
    category = "database"
    version = "0.2.0"
    timeout = 60.0
    retry_limit = 1
    input_schema = SQLInput

    async def execute(
        self, params: SQLInput, *, context: dict | None = None
    ) -> ToolOutput:
        """Delegate the entire pipeline to the SQLEngine."""
        ctx = context or {}
        org_id = ctx.get("organization_id")
        if org_id is None:
            return ToolOutput(
                success=False,
                error="Missing organization_id in context (required for ModelRouter).",
            )

        engine = get_sql_engine()
        response = await engine.execute(
            SQLRequest(
                natural_language=params.natural_language,
                database_id=params.database_id,
                max_rows=params.max_rows,
                organization_id=UUID(org_id) if isinstance(org_id, str) else org_id,
            )
        )

        if not response.success:
            return ToolOutput(
                success=False,
                error=response.error,
                metadata={"sql": response.sql, "warnings": response.warnings},
            )

        return ToolOutput(
            success=True,
            data={
                "results": response.results,
                "columns": response.columns,
                "row_count": response.row_count,
                "execution_ms": response.execution_ms,
                "complexity_score": response.complexity_score,
            },
            metadata={
                "sql": response.sql,
                "explanation": response.explanation,
                "warnings": response.warnings,
            },
        )