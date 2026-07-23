"""CSV Tool — parse and transform CSV files.

Category: files · Capabilities: csv_processing, file_parsing
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class CSVInput(ToolInput):
    file_id: str = Field(..., description="Identifier of the uploaded CSV file.")
    delimiter: str = Field(default=",")
    has_header: bool = Field(default=True)


class CSVTool(PlaceholderTool):
    tool_id = "csv_tool"
    name = "CSV Tool"
    description = "Parse, profile, and transform CSV files."
    category = "files"
    version = "0.1.0"
    timeout = 30.0
    retry_limit = 1
    input_schema = CSVInput
