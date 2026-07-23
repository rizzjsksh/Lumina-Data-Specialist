"""SQL Engine Tool — delegates to the SQL Intelligence Engine (SQLEngine).

Category: database · Capabilities: sql_query, read_data, analytics, reporting
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import Field

from app.tools.base import ToolInput, ToolOutput
from app.tools.adapters._placeholder import PlaceholderTool
from app.sql_engine.engine import get_sql_engine
from app.sql_engine.types import SQLRequest, SQLResponse


class SQLEngineInput(ToolInput):
    """Input for the SQL Engine Tool."""

    question: str = Field(
        ..., description="What the user wants to know in plain English."
    )
    database_id: str = Field(default="main_dataset", description="Target dataset name.")
    max_rows: int = Field(default=1000, ge=1, le=100_000)
    stream: bool = Field(default=False, description="Stream results if true.")
    use_cache: bool = Field(default=True, description="Use query cache if available.")
    semantic_context: dict[str, Any] = Field(
        default_factory=dict, description="Business terms, date ranges, etc."
    )


class SQLEngineTool(PlaceholderTool):
    tool_id = "sql_engine"
    name = "SQL Intelligence Engine"
    description = (
        "Execute natural-language queries against the tenant warehouse via the "
        "SQL Intelligence Engine: planner -> generator -> validator -> optimizer -> "
        "executor -> interpreter. Supports joins, CTEs, window functions, aggregations, "
        "and returns business-friendly explanations."
    )
    category = "database"
    version = "1.0.0"
    timeout = 120.0
    retry_limit = 1
    input_schema = SQLEngineInput

    async def execute(
        self, params: SQLEngineInput, *, context: dict | None = None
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
        response: SQLResponse = await engine.execute(
            SQLRequest(
                question=params.question,
                database_id=params.database_id,
                max_rows=params.max_rows,
                organization_id=UUID(org_id) if isinstance(org_id, str) else org_id,
                stream=params.stream,
                use_cache=params.use_cache,
                semantic_context=params.semantic_context,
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
                "cached": response.cached,
            },
            metadata={
                "sql": response.sql,
                "explanation": response.explanation,
                "interpretation": response.interpretation.__dict__ if response.interpretation else None,
                "warnings": response.warnings,
            },
        )