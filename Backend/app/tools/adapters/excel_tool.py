"""Excel Tool — generate and parse spreadsheets.

Category: reporting · Capabilities: excel_generation, spreadsheet
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class ExcelInput(ToolInput):
    sheets: list[dict] = Field(
        ..., description="List of sheet definitions with name + rows."
    )
    filename: str = Field(default="report.xlsx")


class ExcelTool(PlaceholderTool):
    tool_id = "excel_tool"
    name = "Excel Tool"
    description = "Generate Excel (.xlsx) workbooks from structured data."
    category = "reporting"
    version = "0.1.0"
    timeout = 45.0
    retry_limit = 1
    input_schema = ExcelInput
