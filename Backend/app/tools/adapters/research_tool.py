"""Research Tool — web search and content retrieval.

Category: research · Capabilities: web_research, search
"""

from __future__ import annotations

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class ResearchInput(ToolInput):
    query: str = Field(..., description="Natural-language research query.")
    max_results: int = Field(default=10, ge=1, le=50)
    safe_search: bool = True


class ResearchTool(PlaceholderTool):
    tool_id = "research_tool"
    name = "Research Tool"
    description = "Search the web and retrieve context for a research query."
    category = "research"
    version = "0.1.0"
    timeout = 30.0
    retry_limit = 1
    input_schema = ResearchInput
