"""REST API Tool — call external REST endpoints.

Category: external_api · Capabilities: rest_call, http_request
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class RESTInput(ToolInput):
    url: str = Field(..., description="Fully-qualified target URL.")
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"] = "GET"
    headers: dict[str, str] = Field(default_factory=dict)
    body: dict | None = None
    timeout_seconds: int = Field(default=30, ge=1, le=120)


class RESTAPITool(PlaceholderTool):
    tool_id = "rest_api_tool"
    name = "REST API Tool"
    description = "Invoke external REST endpoints on behalf of the agent."
    category = "external_api"
    version = "0.1.0"
    timeout = 45.0
    retry_limit = 2
    input_schema = RESTInput
