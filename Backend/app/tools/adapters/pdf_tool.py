"""PDF Tool — generate and parse PDF reports.

Category: reporting · Capabilities: pdf_generation, report_generation
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class PDFInput(ToolInput):
    content: str = Field(..., description="Markdown or HTML body of the report.")
    title: str = Field(default="Untitled Report")
    template: str = Field(default="default", description="Template id to use.")


class PDFTool(PlaceholderTool):
    tool_id = "pdf_tool"
    name = "PDF Tool"
    description = "Generate PDF documents from structured content."
    category = "reporting"
    version = "0.1.0"
    timeout = 60.0
    retry_limit = 1
    input_schema = PDFInput
