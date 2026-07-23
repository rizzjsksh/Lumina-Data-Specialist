"""Abstract base class for every tool in the platform.

All specialist agents discover and invoke tools through the
:class:`~app.tools.registry.ToolRegistry`. Tools MUST subclass
:class:`BaseTool` and implement the abstract methods below — this guarantees
a uniform contract for validation, execution, health-checking, and
permissions across the entire ecosystem.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from app.core.logging import get_logger

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Enums / type aliases
# --------------------------------------------------------------------------- #

ToolCategory = Literal[
    "database",
    "analytics",
    "visualization",
    "reporting",
    "memory",
    "files",
    "communication",
    "research",
    "external_api",
]

ToolStatus = Literal["healthy", "degraded", "unavailable"]


# --------------------------------------------------------------------------- #
# Input / Output contracts (Pydantic v2 base — subclasses override)
# --------------------------------------------------------------------------- #


class ToolInput(BaseModel):
    """Base for every tool's input payload. Override with concrete fields."""

    model_config = {"extra": "allow"}


class ToolOutput(BaseModel):
    """Base for every tool's output payload."""

    success: bool = True
    data: Any = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)  # type: ignore[assignment]

    model_config = {"extra": "allow"}


# --------------------------------------------------------------------------- #
# Health snapshot
# --------------------------------------------------------------------------- #


@dataclass
class ToolHealth:
    """Standardized health-check result."""

    status: ToolStatus
    latency_ms: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Permission descriptor
# --------------------------------------------------------------------------- #


@dataclass
class ToolPermissions:
    """Declarative permission requirements for a tool.

    The :class:`~app.tools.permissions.PermissionResolver` intersects this
    with the caller's role, org, and billing tier to return an allow/deny
    decision.
    """

    allowed_roles: list[str] = field(default_factory=lambda: ["*"])
    denied_roles: list[str] = field(default_factory=list)
    min_billing_tier: str = "free"  # free | pro | enterprise
    org_scope: Literal["any", "own"] = "any"

    # Platform & Licensing Layer integration
    required_capabilities: list[str] = field(default_factory=list)  # Capability IDs required
    minimum_plan: str = "starter"  # starter | professional | enterprise


# --------------------------------------------------------------------------- #
# BaseTool — the contract every tool satisfies
# --------------------------------------------------------------------------- #


class BaseTool(abc.ABC):
    """Abstract base for all platform tools.

    Concrete tools set the class attributes below and implement
    :meth:`execute`, :meth:`validate_input`, :meth:`validate_output`, and
    :meth:`health`. The :class:`~app.tools.execution.ToolExecutor`
    orchestrates calls and should be the ONLY entry point used by agents.
    """

    # ---- Identity ----
    tool_id: str = ""
    name: str = ""
    description: str = ""
    category: ToolCategory = "external_api"
    version: str = "0.1.0"

    # ---- Operational ----
    permissions: ToolPermissions = field(default_factory=ToolPermissions)
    timeout: float = 30.0
    retry_limit: int = 0

    # ---- Platform & Licensing Layer ----
    required_capabilities: list[str] = field(default_factory=list)
    minimum_plan: str = "starter"

    # ---- Schemas (override in concrete subclasses) ----
    input_schema: type[ToolInput] = ToolInput
    output_schema: type[ToolOutput] = ToolOutput

    # ------------------------------------------------------------------ #
    # Abstract interface
    # ------------------------------------------------------------------ #

    @abc.abstractmethod
    async def execute(self, params: ToolInput, *, context: dict[str, Any] | None = None) -> ToolOutput:
        """Run the tool.

        ``context`` carries request-scoped data: ``organization_id``,
        ``user_id``, ``session_id``, etc. Implementations MUST NOT block the
        event loop — use ``asyncio`` I/O.
        """
        ...

    @abc.abstractmethod
    async def validate_input(self, params: ToolInput) -> bool:
        """Return True if ``params`` is semantically valid for this tool.

        Called before :meth:`execute`. Raise ``ValidationError`` on failure
        or return ``False`` — the executor will translate either path.
        """
        ...

    @abc.abstractmethod
    async def validate_output(self, result: ToolOutput) -> bool:
        """Return True if ``result`` is structurally valid."""
        ...

    @abc.abstractmethod
    async def health(self) -> ToolHealth:
        """Return a :class:`ToolHealth` snapshot for monitoring."""
        ...

    # ------------------------------------------------------------------ #
    # Shared helpers
    # ------------------------------------------------------------------ #

    @classmethod
    def metadata(cls) -> dict[str, Any]:
        """Return a serialisable dict describing the tool."""
        return {
            "tool_id": cls.tool_id,
            "name": cls.name,
            "description": cls.description,
            "category": cls.category,
            "version": cls.version,
            "permissions": {
                "allowed_roles": cls.permissions.allowed_roles,
                "denied_roles": cls.permissions.denied_roles,
                "min_billing_tier": cls.permissions.min_billing_tier,
                "org_scope": cls.permissions.org_scope,
                "required_capabilities": cls.permissions.required_capabilities,
                "minimum_plan": cls.permissions.minimum_plan,
            },
            "required_capabilities": cls.required_capabilities,
            "minimum_plan": cls.minimum_plan,
            "timeout": cls.timeout,
            "retry_limit": cls.retry_limit,
            "input_schema": cls.input_schema.model_json_schema(),
            "output_schema": cls.output_schema.model_json_schema(),
        }

    def parse_input(self, raw: dict[str, Any]) -> ToolInput:
        """Coerce a raw dict into the tool's typed input model."""
        try:
            return self.input_schema.model_validate(raw)
        except ValidationError as exc:
            logger.warning(
                "tool.input_invalid", tool=self.tool_id, errors=exc.errors()
            )
            raise

    def parse_output(self, raw: dict[str, Any]) -> ToolOutput:
        """Coerce a raw dict into the tool's typed output model."""
        try:
            return self.output_schema.model_validate(raw)
        except ValidationError as exc:
            logger.warning(
                "tool.output_invalid", tool=self.tool_id, errors=exc.errors()
            )
            raise
