"""Python Tool — sandboxed Python analysis.

Category: analytics · Capabilities: python_analysis, statistics, computation
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class PythonInput(ToolInput):
    code: str = Field(..., description="Python code to execute in the sandbox.")
    timeout_seconds: int = Field(default=30, ge=1, le=120)


class PythonTool(PlaceholderTool):
    tool_id = "python_tool"
    name = "Python Tool"
    description = "Run sandboxed Python analysis code (stats, transforms, …)."
    category = "analytics"
    version = "0.1.0"
    timeout = 60.0
    retry_limit = 0
    input_schema = PythonInput
