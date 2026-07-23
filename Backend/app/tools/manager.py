"""ToolManager — the facade specialist agents use.

The Supervisor and every specialist agent talk to **this** object only.
It wires the four subsystems together behind a narrow API:

* :meth:`register_tool`        — install a tool (admin/boot path)
* :meth:`discover`             — let the Supervisor ask "which tool for X?"
* :meth:`invoke`               — run a tool by id, full safety guarantees
* :meth:`invoke_for_task`      — one-shot: capability resolution + execute
* :meth:`list_tools`           — catalog metadata for the ``/tools`` endpoint
* :meth:`health`               — aggregate health probe

Everything else (:class:`ToolRegistry`, :class:`ToolExecutor`,
:class:`CapabilityRouter`, :class:`PermissionResolver`) is an
implementation detail the rest of the codebase never imports directly.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.logging import get_logger
from app.tools.base import BaseTool
from app.tools.capability_router import (
    CapabilityRouter,
    ToolAffinity,
    get_capability_router,
)
from app.tools.execution import ToolExecutor, get_tool_executor
from app.tools.permissions import (
    CallerProfile,
    PermissionResolver,
    get_permission_resolver,
)
from app.tools.registry import ToolRegistry, get_registry
from app.tools.schemas import (
    CapabilityResolution,
    ToolAvailabilityResponse,
    ToolExecutionResult,
    ToolHealthResponse,
    ToolMetadata,
)

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Manager
# --------------------------------------------------------------------------- #


class ToolManager:
    """Facade over the Tool Registry subsystem.

    Construct with defaults for runtime; tests inject fakes.
    """

    def __init__(
        self,
        *,
        registry: ToolRegistry | None = None,
        executor: ToolExecutor | None = None,
        capability_router: CapabilityRouter | None = None,
        permission_resolver: PermissionResolver | None = None,
    ) -> None:
        self._registry = registry or get_registry()
        self._executor = executor or get_tool_executor()
        self._router = capability_router or get_capability_router()
        self._perms = permission_resolver or get_permission_resolver()

    # ------------------------------------------------------------------ #
    # Registration & catalog
    # ------------------------------------------------------------------ #

    def register_tool(
        self,
        tool: BaseTool,
        *,
        capabilities: list[str] | None = None,
        replace: bool = False,
    ) -> None:
        """Install ``tool`` in the registry."""
        if replace:
            self._registry.replace(tool, capabilities=capabilities)
        else:
            self._registry.register(tool, capabilities=capabilities)

    def remove_tool(self, tool_id: str, *, version: str | None = None) -> None:
        """Uninstall a tool (optionally pin a specific version)."""
        self._registry.remove(tool_id, version=version)

    def list_tools(self) -> list[ToolMetadata]:
        """Return catalog metadata for every registered tool."""
        return self._registry.list_all()

    def list_capabilities(self) -> list[str]:
        """Return the unified capability taxonomy."""
        return self._registry.list_capabilities()

    # ------------------------------------------------------------------ #
    # Discovery & invocation
    # ------------------------------------------------------------------ #

    async def discover(
        self,
        *,
        task_description: str,
        caller: CallerProfile,
        affinity: ToolAffinity | None = None,
    ) -> CapabilityResolution:
        """Ask the Capability Router for the best tool match for the task.

        The Supervisor's Task Router node calls this when it needs to pick a
        tool for a sub-task it received from the decomposer.
        """
        return await self._router.resolve(
            task_description=task_description,
            caller=caller,
            affinity=affinity,
        )

    async def invoke(
        self,
        tool_id: str,
        *,
        inputs: dict[str, Any],
        caller: CallerProfile,
        context: dict[str, Any] | None = None,
        version: str | None = None,
    ) -> ToolExecutionResult:
        """Execute a tool by id, with full safety guarantees."""
        return await self._executor.execute(
            tool_id,
            inputs=inputs,
            caller=caller,
            context=context,
            version=version,
        )

    async def invoke_for_task(
        self,
        *,
        task_description: str,
        inputs: dict[str, Any],
        caller: CallerProfile,
        affinity: ToolAffinity | None = None,
        context: dict[str, Any] | None = None,
    ) -> ToolExecutionResult:
        """One-shot: resolve capability → pick tool → execute.

        If the Capability Router selects no tool, the result carries
        ``success=False`` and a descriptive error so the Supervisor's
        Reflection node can choose to retry or fall back.
        """
        resolution = await self.discover(
            task_description=task_description,
            caller=caller,
            affinity=affinity,
        )
        if resolution.selected_tool_id is None:
            return ToolExecutionResult(
                tool_id="unknown",
                success=False,
                error="No available tool matched the task capability.",
                metadata={"resolution": resolution.model_dump()},
            )

        return await self.invoke(
            resolution.selected_tool_id,
            inputs=inputs,
            caller=caller,
            context=context,
        )

    # ------------------------------------------------------------------ #
    # Health
    # ------------------------------------------------------------------ #

    async def health(self) -> list[ToolHealthResponse]:
        """Run health probes on every registered tool."""
        return await self._registry.health_all()

    async def check_tool_availability(self, tool_id: str) -> ToolAvailabilityResponse:
        """Probe a single tool's availability."""
        return await self._registry.check_availability(tool_id)


# --------------------------------------------------------------------------- #
# Singleton
# --------------------------------------------------------------------------- #


_manager_singleton: ToolManager | None = None


def get_tool_manager() -> ToolManager:
    """Return the process-wide :class:`ToolManager`."""
    global _manager_singleton  # noqa: PLW0603
    if _manager_singleton is None:
        _manager_singleton = ToolManager()
    return _manager_singleton


def reset_tool_manager() -> None:
    """Clear the singleton — used by tests that need a fresh registry."""
    global _manager_singleton  # noqa: PLW0603
    _manager_singleton = None
    # Also reset the underlying singletons the manager wires together.
    from app.tools.registry import _registry_singleton
    from app.tools.execution import _executor_singleton
    from app.tools.capability_router import _capability_router_singleton
    from app.tools.permissions import _permission_resolver

    import app.tools.registry as reg_mod
    import app.tools.execution as exec_mod
    import app.tools.capability_router as cr_mod
    import app.tools.permissions as perm_mod

    reg_mod._registry_singleton = None
    exec_mod._executor_singleton = None
    cr_mod._capability_router_singleton = None
    perm_mod._permission_resolver = None
