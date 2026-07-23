"""Centralized tool registry.

The registry is the single source of truth for every tool available to the
platform. Specialist agents never instantiate tools directly — they discover
them by id, name, or capability through this registry.

Responsibilities
----------------
* **Register** / **remove** tools (idempotent, version-aware)
* **Search** tools by name (fuzzy/substring), category, or capability tag
* **Get** a tool instance by ``tool_id``
* **List capabilities** aggregated across all registered tools
* **Check availability** (live health probe)
* **Version management** — multiple versions of the same tool coexist; the
  registry exposes ``latest`` and ``get_version`` accessors
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.core.exceptions import NotFoundError, ConflictError
from app.core.logging import get_logger
from app.tools.base import BaseTool, ToolHealth, ToolStatus
from app.tools.schemas import ToolMetadata, ToolAvailabilityResponse, ToolHealthResponse

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #


class ToolRegistry:
    """In-memory tool registry.

    Tools are keyed by ``(tool_id, version)`` so multiple versions can
    coexist. The registry also maintains a reverse index from capability
    tags to tool ids for fast CapabilityRouter lookups.
    """

    def __init__(self) -> None:
        # (tool_id, version) -> BaseTool instance
        self._tools: dict[tuple[str, str], BaseTool] = {}
        # tool_id -> {version: instance} (convenience for "latest")
        self._by_id: dict[str, dict[str, BaseTool]] = defaultdict(dict)
        # capability -> set of tool_ids
        self._capability_index: dict[str, set[str]] = defaultdict(set)

    # ------------------------------------------------------------------ #
    # Register / remove
    # ------------------------------------------------------------------ #

    def register(self, tool: BaseTool, *, capabilities: list[str] | None = None) -> None:
        """Register a tool instance.

        Raises :class:`ConflictError` if the exact ``(tool_id, version)``
        pair is already registered — overwrite is intentional via
        :meth:`replace`.
        """
        key = (tool.tool_id, tool.version)
        if key in self._tools:
            raise ConflictError(
                f"Tool '{tool.tool_id}' v{tool.version} already registered",
                details={"tool_id": tool.tool_id, "version": tool.version},
            )

        self._tools[key] = tool
        self._by_id[tool.tool_id][tool.version] = tool

        caps = capabilities or []
        for cap in caps:
            self._capability_index[cap].add(tool.tool_id)

        logger.info(
            "tool.registered",
            tool_id=tool.tool_id, version=tool.version,
            category=tool.category, capabilities=caps,
        )

    def replace(self, tool: BaseTool, *, capabilities: list[str] | None = None) -> None:
        """Overwrite an existing ``(tool_id, version)`` entry."""
        key = (tool.tool_id, tool.version)
        if key in self._tools:
            self.remove(tool.tool_id, version=tool.version)
        self.register(tool, capabilities=capabilities)

    def remove(self, tool_id: str, *, version: str | None = None) -> None:
        """Remove a tool (all versions or a specific one)."""
        if tool_id not in self._by_id:
            raise NotFoundError(
                f"Tool '{tool_id}' not found",
                details={"tool_id": tool_id},
            )

        if version is not None:
            self._tools.pop((tool_id, version), None)
            self._by_id[tool_id].pop(version, None)
            if not self._by_id[tool_id]:
                self._by_id.pop(tool_id, None)
            logger.info("tool.removed", tool_id=tool_id, version=version)
            return

        versions = list(self._by_id[tool_id].keys())
        for v in versions:
            self._tools.pop((tool_id, v), None)
            self._by_id[tool_id].pop(v, None)
        self._by_id.pop(tool_id, None)
        logger.info("tool.removed.all", tool_id=tool_id, versions=versions)

    # ------------------------------------------------------------------ #
    # Get / search
    # ------------------------------------------------------------------ #

    def get(self, tool_id: str, *, version: str | None = None) -> BaseTool:
        """Return a tool instance by id, optionally pinned to ``version``.

        Defaults to the highest registered version for ``tool_id``.
        """
        if tool_id not in self._by_id:
            raise NotFoundError(
                f"Tool '{tool_id}' not registered",
                details={"tool_id": tool_id},
            )

        if version is not None:
            if version not in self._by_id[tool_id]:
                raise NotFoundError(
                    f"Tool '{tool_id}' v{version} not registered",
                    details={"tool_id": tool_id, "version": version},
                )
            return self._by_id[tool_id][version]

        # latest = highest semver-ish string
        latest_version = max(self._by_id[tool_id].keys())
        return self._by_id[tool_id][latest_version]

    def search(
        self,
        *,
        name: str | None = None,
        category: str | None = None,
        capability: str | None = None,
    ) -> list[BaseTool]:
        """Return every tool matching the given filters (AND semantics)."""
        results: list[BaseTool] = []
        for tool in self._tools.values():
            if name and name.lower() not in tool.name.lower():
                continue
            if category and tool.category != category:
                continue
            if capability:
                if tool.tool_id not in self._capability_index.get(capability, set()):
                    continue
            results.append(tool)
        return results

    def list_all(self) -> list[ToolMetadata]:
        """Return metadata for every registered tool (latest version only)."""
        out: list[ToolMetadata] = []
        for tool_id, versions in self._by_id.items():
            latest = max(versions.keys())
            out.append(self._to_metadata(versions[latest]))
        return out

    # ------------------------------------------------------------------ #
    # Capabilities
    # ------------------------------------------------------------------ #

    def list_capabilities(self) -> list[str]:
        """Return the universe of capability tags known to the registry."""
        return sorted(self._capability_index.keys())

    def tools_for_capability(self, capability: str) -> list[BaseTool]:
        """Return every tool advertising ``capability`` (any version)."""
        tool_ids = self._capability_index.get(capability, set())
        return [self.get(tid) for tid in tool_ids if tid in self._by_id]

    # ------------------------------------------------------------------ #
    # Availability / health
    # ------------------------------------------------------------------ #

    async def check_availability(self, tool_id: str) -> ToolAvailabilityResponse:
        """Live health probe for a single tool."""
        if tool_id not in self._by_id:
            return ToolAvailabilityResponse(
                tool_id=tool_id, available=False, reason="not registered",
            )
        try:
            tool = self.get(tool_id)
            health = await tool.health()
            return ToolAvailabilityResponse(
                tool_id=tool_id,
                available=health.status != "unavailable",
                reason=health.status,
            )
        except Exception as exc:  # noqa: BLE001
            return ToolAvailabilityResponse(
                tool_id=tool_id, available=False, reason=str(exc),
            )

    async def health_all(self) -> list[ToolHealthResponse]:
        """Run health checks for every registered tool (concurrently)."""
        import asyncio
        tasks = []
        for tool_id, versions in self._by_id.items():
            latest = max(versions.keys())
            tasks.append(self._health_one(tool_id, versions[latest]))
        return await asyncio.gather(*tasks, return_exceptions=False)

    async def _health_one(self, tool_id: str, tool: BaseTool) -> ToolHealthResponse:
        try:
            h: ToolHealth = await tool.health()
            return ToolHealthResponse(
                tool_id=tool_id,
                status=h.status,
                latency_ms=h.latency_ms,
                details=h.details,
            )
        except Exception as exc:  # noqa: BLE001
            return ToolHealthResponse(
                tool_id=tool_id, status="unavailable", details={"error": str(exc)},
            )

    # ------------------------------------------------------------------ #
    # Versioning
    # ------------------------------------------------------------------ #

    def get_version(self, tool_id: str, version: str) -> BaseTool:
        """Pin a specific version."""
        return self.get(tool_id, version=version)

    def latest_version(self, tool_id: str) -> str:
        """Return the highest registered version string for ``tool_id``."""
        if tool_id not in self._by_id:
            raise NotFoundError(
                f"Tool '{tool_id}' not registered",
                details={"tool_id": tool_id},
            )
        return max(self._by_id[tool_id].keys())

    def versions(self, tool_id: str) -> list[str]:
        """Return every registered version for ``tool_id``."""
        if tool_id not in self._by_id:
            return []
        return sorted(self._by_id[tool_id].keys())

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #

    def _to_metadata(self, tool: BaseTool) -> ToolMetadata:
        perms = tool.permissions
        from app.tools.schemas import ToolPermissionsSchema
        return ToolMetadata(
            tool_id=tool.tool_id,
            name=tool.name,
            description=tool.description,
            category=tool.category,
            version=tool.version,
            permissions=ToolPermissionsSchema(
                allowed_roles=perms.allowed_roles,
                denied_roles=perms.denied_roles,
                min_billing_tier=perms.min_billing_tier,
                org_scope=perms.org_scope,
            ),
            timeout=tool.timeout,
            retry_limit=tool.retry_limit,
            capabilities=[
                cap for cap, ids in self._capability_index.items()
                if tool.tool_id in ids
            ],
            input_schema=tool.input_schema.model_json_schema(),
            output_schema=tool.output_schema.model_json_schema(),
        )

    # Convenience: allow ``len(registry)`` and ``tool_id in registry``.
    def __len__(self) -> int:
        return len(self._by_id)

    def __contains__(self, tool_id: str) -> bool:
        return tool_id in self._by_id


# --------------------------------------------------------------------------- #
# Singleton
# --------------------------------------------------------------------------- #


_registry_singleton: ToolRegistry | None = None


def get_registry() -> ToolRegistry:
    """Return the process-wide :class:`ToolRegistry`."""
    global _registry_singleton  # noqa: PLW0603
    if _registry_singleton is None:
        _registry_singleton = ToolRegistry()
    return _registry_singleton
