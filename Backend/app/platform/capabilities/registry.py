"""
Capability Registry - Centralized capability management.

Provides capability lookup, validation, plan-based filtering, and
integration with the existing Tool Registry and Capability Router.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from app.platform.capabilities.models import (
    Capability,
    CapabilityCategory,
    DEFAULT_CAPABILITIES,
    PlanTier,
)


@dataclass(frozen=True, slots=True)
class CapabilityResolution:
    """Result of capability availability check."""

    capability_id: str
    available: bool
    reason: str | None = None
    required_plan: PlanTier | None = None
    current_plan: PlanTier | None = None
    missing_dependencies: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "capability_id": self.capability_id,
            "available": self.available,
            "reason": self.reason,
            "required_plan": self.required_plan.value if self.required_plan else None,
            "current_plan": self.current_plan.value if self.current_plan else None,
            "missing_dependencies": list(self.missing_dependencies),
        }


class CapabilityRegistry:
    """
    Centralized capability registry.

    Features:
    - Capability CRUD operations
    - Plan-based capability filtering
    - Dependency resolution
    - Organization-scoped capability overrides
    - Integration with Tool Registry capabilities
    """

    def __init__(self):
        self._capabilities: dict[str, Capability] = {}
        self._org_overrides: dict[str, dict[str, Capability]] = {}  # org_id -> {cap_id -> Capability}
        self._load_defaults()

    def _load_defaults(self) -> None:
        """Load default capability definitions."""
        for cap in DEFAULT_CAPABILITIES.values():
            self._capabilities[cap.id] = cap

    # --- Core CRUD ---

    def register(self, capability: Capability) -> None:
        """Register a new capability or update existing."""
        self._capabilities[capability.id] = capability

    def unregister(self, capability_id: str) -> bool:
        """Unregister a capability. Returns True if existed."""
        if capability_id in self._capabilities:
            del self._capabilities[capability_id]
            return True
        return False

    def get(self, capability_id: str) -> Capability | None:
        """Get capability by ID."""
        return self._capabilities.get(capability_id)

    def get_or_raise(self, capability_id: str) -> Capability:
        """Get capability or raise KeyError."""
        cap = self._capabilities.get(capability_id)
        if cap is None:
            raise KeyError(f"Capability '{capability_id}' not found")
        return cap

    def list_all(self) -> list[Capability]:
        """List all registered capabilities."""
        return list(self._capabilities.values())

    def list_by_category(self, category: CapabilityCategory) -> list[Capability]:
        """List capabilities by category."""
        return [c for c in self._capabilities.values() if c.category == category]

    def list_enabled(self) -> list[Capability]:
        """List globally enabled capabilities."""
        return [c for c in self._capabilities.values() if c.enabled]

    # --- Plan-based filtering ---

    def get_capabilities_for_plan(self, plan: PlanTier) -> list[Capability]:
        """Get all capabilities available for a given plan tier."""
        return [
            c for c in self._capabilities.values()
            if c.is_available_for_plan(plan)
        ]

    def get_enabled_for_plan(self, plan: PlanTier) -> list[Capability]:
        """Get enabled capabilities for a plan."""
        return [c for c in self.get_capabilities_for_plan(plan) if c.enabled]

    # --- Dependency resolution ---

    def resolve_dependencies(self, capability_ids: set[str]) -> set[str]:
        """
        Resolve all transitive dependencies for a set of capabilities.

        Returns the closure of all required capabilities.
        """
        resolved = set(capability_ids)
        changed = True

        while changed:
            changed = False
            for cap_id in list(resolved):
                cap = self._capabilities.get(cap_id)
                if cap:
                    for dep_id in cap.dependencies:
                        if dep_id not in resolved:
                            resolved.add(dep_id)
                            changed = True
        return resolved

    def check_dependencies(self, capability_id: str, enabled_ids: set[str]) -> tuple[str, ...]:
        """Check if all dependencies for a capability are satisfied."""
        cap = self._capabilities.get(capability_id)
        if not cap:
            return ()
        return tuple(dep for dep in cap.dependencies if dep not in enabled_ids)

    # --- Organization overrides ---

    def set_org_override(self, org_id: str, capability: Capability) -> None:
        """Set organization-specific capability override."""
        if org_id not in self._org_overrides:
            self._org_overrides[org_id] = {}
        self._org_overrides[org_id][capability.id] = capability

    def get_org_override(self, org_id: str, capability_id: str) -> Capability | None:
        """Get organization-specific capability override."""
        return self._org_overrides.get(org_id, {}).get(capability_id)

    def get_effective_capability(self, org_id: str, capability_id: str) -> Capability | None:
        """Get effective capability for an organization (override or global)."""
        override = self.get_org_override(org_id, capability_id)
        if override:
            return override
        return self.get(capability_id)

    def list_org_capabilities(self, org_id: str, plan: PlanTier) -> list[Capability]:
        """List all effective capabilities for an organization at a plan tier."""
        result = []
        for cap in self._capabilities.values():
            if not cap.is_available_for_plan(plan):
                continue
            effective = self.get_effective_capability(org_id, cap.id)
            if effective and effective.enabled:
                result.append(effective)
        return result

    # --- Availability checks ---

    def check_availability(
        self,
        capability_id: str,
        org_plan: PlanTier,
        org_id: str | None = None,
        enabled_capabilities: set[str] | None = None,
    ) -> CapabilityResolution:
        """
        Check if a capability is available for an organization.

        Args:
            capability_id: Capability to check
            org_plan: Organization's current plan tier
            org_id: Optional organization ID for override lookup
            enabled_capabilities: Set of explicitly enabled capability IDs for the org

        Returns:
            CapabilityResolution with availability details
        """
        cap = self.get(capability_id)
        if not cap:
            return CapabilityResolution(
                capability_id=capability_id,
                available=False,
                reason=f"Capability '{capability_id}' not found",
            )

        # Check global enabled flag
        if not cap.enabled:
            return CapabilityResolution(
                capability_id=capability_id,
                available=False,
                reason="Capability is globally disabled",
            )

        # Check plan tier
        if not org_plan.includes(cap.minimum_plan):
            return CapabilityResolution(
                capability_id=capability_id,
                available=False,
                reason=f"Requires {cap.minimum_plan.value} plan or higher",
                required_plan=cap.minimum_plan,
                current_plan=org_plan,
            )

        # Check organization override
        if org_id:
            override = self.get_org_override(org_id, capability_id)
            if override and not override.enabled:
                return CapabilityResolution(
                    capability_id=capability_id,
                    available=False,
                    reason="Capability disabled for this organization",
                )

        # Check dependencies
        enabled = enabled_capabilities or set()
        missing = self.check_dependencies(capability_id, enabled)
        if missing:
            return CapabilityResolution(
                capability_id=capability_id,
                available=False,
                reason=f"Missing required dependencies: {', '.join(missing)}",
                missing_dependencies=missing,
            )

        return CapabilityResolution(
            capability_id=capability_id,
            available=True,
        )

    def check_multiple(
        self,
        capability_ids: list[str],
        org_plan: PlanTier,
        org_id: str | None = None,
        enabled_capabilities: set[str] | None = None,
    ) -> dict[str, CapabilityResolution]:
        """Check availability for multiple capabilities."""
        return {
            cap_id: self.check_availability(cap_id, org_plan, org_id, enabled_capabilities)
            for cap_id in capability_ids
        }

    # --- Tool Registry integration ---

    def get_tool_capabilities(self) -> dict[str, list[str]]:
        """
        Get mapping of tool_id -> capability_ids for Tool Registry integration.

        This maps platform capabilities to the Tool Registry's capability tags.
        """
        # This mapping connects platform capabilities to tool capabilities
        return {
            "sql_engine": ["database", "sql_query", "read_data", "analytics", "reporting", "business_intelligence"],
            "python_engine": [
                "analytics", "data_cleaning", "profiling", "statistics",
                "correlation", "regression", "forecasting", "clustering",
                "anomaly_detection", "time_series", "hypothesis_testing",
                "feature_engineering", "recommendation"
            ],
            "visualization_engine": ["visualization", "chart_generation", "plotting"],
            "research_engine": ["research", "web_research", "search"],
            "rag": ["memory", "memory_store", "memory_retrieve"],
            "csv_upload": ["files", "csv_processing", "file_parsing"],
            "excel_upload": ["files", "excel_processing", "file_parsing"],
            "pdf_upload": ["files", "pdf_processing", "file_parsing"],
            "warehouse_connectors": ["database", "sql_query", "read_data"],
            "api_access": ["external_api", "rest_call", "http_request"],
            "email_tool": ["communication", "email_send", "notification"],
            "autonomous_agents": ["task_execution", "multi_agent"],
        }

    def sync_with_tool_registry(self, tool_manager) -> None:
        """
        Synchronize capabilities with Tool Registry.

        Updates capability enabled state based on registered tools.
        """
        tool_caps = self.get_tool_capabilities()
        registered_tools = set()

        # Collect all capabilities provided by registered tools
        for tool_id, caps in tool_caps.items():
            if tool_manager.registry.get(tool_id):
                registered_tools.update(caps)

        # Update capability enabled state based on tool availability
        for cap_id, cap in self._capabilities.items():
            if cap_id in tool_caps:
                # Capability is backed by tools - enable if any tool is available
                tool_ids = [t for t, c in tool_caps.items() if cap_id in c]
                has_tool = any(tool_manager.registry.get(tid) for tid in tool_ids)
                if has_tool != cap.enabled:
                    # Create updated capability with new enabled state
                    updated = Capability(
                        id=cap.id,
                        name=cap.name,
                        description=cap.description,
                        category=cap.category,
                        minimum_plan=cap.minimum_plan,
                        enabled=has_tool,
                        dependencies=cap.dependencies,
                        metadata=cap.metadata,
                    )
                    self._capabilities[cap_id] = updated

    # --- Serialization ---

    def to_dict(self) -> dict[str, Any]:
        """Serialize registry for API response."""
        return {
            "capabilities": [c.to_dict() for c in self._capabilities.values()],
            "categories": [c.value for c in CapabilityCategory],
            "plans": [p.value for p in PlanTier],
        }

    def __iter__(self) -> Iterator[Capability]:
        return iter(self._capabilities.values())

    def __len__(self) -> int:
        return len(self._capabilities)

    def __contains__(self, capability_id: str) -> bool:
        return capability_id in self._capabilities


# Global singleton instance
_registry: CapabilityRegistry | None = None


def get_capability_registry() -> CapabilityRegistry:
    """Get the global capability registry instance."""
    global _registry
    if _registry is None:
        _registry = CapabilityRegistry()
    return _registry


def reset_capability_registry() -> None:
    """Reset the global registry (for testing)."""
    global _registry
    _registry = None