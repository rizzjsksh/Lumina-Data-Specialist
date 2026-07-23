"""Email Tool — send transactional emails.

Category: communication · Capabilities: email_send, notification
"""

from __future__ import annotations

from pydantic import EmailStr, Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput


class EmailInput(ToolInput):
    to: list[EmailStr] = Field(..., description="Recipient email addresses.")
    subject: str = Field(..., min_length=1)
    body: str = Field(..., min_length=1)
    is_html: bool = False


class EmailTool(PlaceholderTool):
    tool_id = "email_tool"
    name = "Email Tool"
    description = "Send transactional email on behalf of the organisation."
    category = "communication"
    version = "0.1.0"
    timeout = 20.0
    retry_limit = 2
    input_schema = EmailInput
