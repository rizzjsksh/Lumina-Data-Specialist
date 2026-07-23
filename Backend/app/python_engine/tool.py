"""Python Engine Tool - delegates to the PythonEngine.

Category: analytics · Capabilities: data_cleaning, profiling, statistics, correlation, 
regression, forecasting, clustering, anomaly_detection, time_series, hypothesis_testing, 
feature_engineering, recommendation
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import Field

from app.tools.base import ToolInput, ToolOutput
from app.tools.adapters._placeholder import PlaceholderTool
from app.python_engine.engine import get_python_engine
from app.python_engine.types import AnalysisRequest, AnalysisType


class PythonEngineInput(ToolInput):
    """Input for the Python Engine Tool."""

    analysis_type: str = Field(..., description="Type of analysis to perform.")
    data_source: str = Field(..., description="Reference to data (SQL result, file, etc.).")
    parameters: dict[str, Any] = Field(
        default_factory=dict, description="Analysis-specific parameters."
    )
    max_rows: int = Field(default=100_000, ge=1, le=1_000_000)


class PythonEngineTool(PlaceholderTool):
    tool_id = "python_engine"
    name = "Python Analytics Engine"
    description = (
        "Execute advanced analytics on structured data: cleaning, profiling, statistics, "
        "correlation, regression, forecasting, clustering, anomaly detection, time series, "
        "hypothesis testing, feature engineering, and business recommendations."
    )
    category = "analytics"
    version = "1.0.0"
    timeout = 300.0  # 5 minutes for complex analyses
    retry_limit = 1
    input_schema = PythonEngineInput

    async def execute(
        self, params: PythonEngineInput, *, context: dict | None = None
    ) -> ToolOutput:
        """Delegate to PythonEngine."""
        ctx = context or {}
        org_id = ctx.get("organization_id")
        if org_id is None:
            return ToolOutput(
                success=False,
                error="Missing organization_id in context (required for ModelRouter).",
            )

        engine = get_python_engine()

        # Map analysis type string to enum
        try:
            analysis_type = AnalysisType(params.analysis_type)
        except ValueError:
            return ToolOutput(
                success=False,
                error=f"Unknown analysis type: {params.analysis_type}",
            )

        request = AnalysisRequest(
            analysis_type=analysis_type,
            data_source=params.data_source,
            organization_id=UUID(org_id) if isinstance(org_id, str) else org_id,
            parameters=params.parameters,
            max_rows=params.max_rows,
        )

        try:
            result = await engine.analyze(request)

            if not result.success:
                return ToolOutput(
                    success=False,
                    error=result.error,
                    metadata={"warnings": result.warnings, "request_id": result.query_id},
                )

            return ToolOutput(
                success=True,
                data={
                    "result": result.data,
                    "charts_data": result.charts_data,
                    "executive_summary": result.executive_summary,
                    "technical_summary": result.technical_summary,
                    "next_suggested_analyses": [t.value for t in result.next_suggested_analyses],
                },
                metadata={
                    "execution_ms": result.execution_ms,
                    "query_id": result.query_id,
                    "warnings": result.warnings,
                },
            )
        except Exception as exc:
            return ToolOutput(
                success=False,
                error=f"Analysis failed: {exc}",
            )