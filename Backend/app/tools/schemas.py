"""Pydantic v2 schemas for the Tool Registry subsystem.

These DTOs are the public wire format used by the :class:`ToolRegistry`,
:class:`ToolExecutor`, and :class:`CapabilityRouter`. They decouple tool
metadata from the live :class:`BaseTool` instances so the registry can be
serialised for API responses, persisted, or sent to the Supervisor planner
without holding tool objects.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.tools.base import ToolCategory, ToolStatus


# --------------------------------------------------------------------------- #
# Tool metadata
# --------------------------------------------------------------------------- #


class ToolPermissionsSchema(BaseModel):
    """Serialisable view of :class:`app.tools.base.ToolPermissions`."""

    allowed_roles: list[str] = Field(default_factory=lambda: ["*"])
    denied_roles: list[str] = Field(default_factory=list)
    min_billing_tier: str = "free"
    org_scope: str = "any"


class ToolMetadata(BaseModel):
    """Complete metadata for a registered tool."""

    tool_id: str
    name: str
    description: str = ""
    category: ToolCategory
    version: str = "0.1.0"
    permissions: ToolPermissionsSchema = Field(default_factory=ToolPermissionsSchema)
    timeout: float = 30.0
    retry_limit: int = 0
    capabilities: list[str] = Field(default_factory=list)
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Health
# --------------------------------------------------------------------------- #


class ToolHealthResponse(BaseModel):
    """Health-check result returned by the registry."""

    tool_id: str
    status: ToolStatus = "healthy"
    latency_ms: float = 0.0
    details: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Execution
# --------------------------------------------------------------------------- #


class ToolExecutionRequest(BaseModel):
    """Request body for invoking a tool through the executor."""

    tool_id: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class ToolExecutionResult(BaseModel):
    """Standardized result envelope returned by :class:`ToolExecutor`."""

    tool_id: str
    success: bool
    data: Any = None
    error: str | None = None
    retries_used: int = 0
    elapsed_ms: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Capability routing
# --------------------------------------------------------------------------- #


class CapabilityMatch(BaseModel):
    """A single (capability, tool) pairing returned by the CapabilityRouter."""

    capability: str
    tool_id: str
    tool_name: str
    score: float = 1.0  # 0..1 — higher == better match


class CapabilityResolution(BaseModel):
    """The full resolution result for a task."""

    task_description: str
    detected_capability: str
    matches: list[CapabilityMatch] = Field(default_factory=list)
    selected_tool_id: str | None = None
    fallback_tool_id: str | None = None


# --------------------------------------------------------------------------- #
# Registry management
# --------------------------------------------------------------------------- #


class ToolRegistrationRequest(BaseModel):
    """Request to register a tool (admin/internal API only)."""

    tool_id: str
    name: str
    description: str = ""
    category: ToolCategory
    version: str = "0.1.0"
    capabilities: list[str] = Field(default_factory=list)
    permissions: ToolPermissionsSchema = Field(default_factory=ToolPermissionsSchema)
    timeout: float = 30.0
    retry_limit: int = 0


class ToolAvailabilityResponse(BaseModel):
    """Availability check for a single tool."""

    tool_id: str
    available: bool
    reason: str | None = None


# --------------------------------------------------------------------------- #
# ORM-friendly base
# --------------------------------------------------------------------------- #


class ORMBase(BaseModel):
    """Common config for schemas that may map to ORM rows."""

    model_config = ConfigDict(from_attributes=True)
