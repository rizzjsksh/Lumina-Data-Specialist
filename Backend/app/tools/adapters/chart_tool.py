"""Chart Tool — declarative chart generation (Vega-Lite / custom).

Category: visualization · Capabilities: chart_generation, plotting
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class ChartInput(ToolInput):
    spec: dict = Field(..., description="Declarative chart specification.")
    output_format: str = Field(default="png", description="png | svg | json")


class ChartTool(PlaceholderTool):
    tool_id = "chart_tool"
    name = "Chart Tool"
    description = "Render charts from a declarative specification."
    category = "visualization"
    version = "0.1.0"
    timeout = 30.0
    retry_limit = 1
    input_schema = ChartInput
