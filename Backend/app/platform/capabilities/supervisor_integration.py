"""
Supervisor Integration - Capability checking for LangGraph Supervisor.

Provides pre-execution capability validation that integrates with the Platform
License Manager without modifying the Supervisor logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from app.platform.capabilities.models import PlanTier
from app.platform.capabilities.registry import get_capability_registry
from app.platform.licensing.manager import get_license_manager


@dataclass(frozen=True, slots=True)
class CapabilityGateResult:
    """Result of a capability gate check."""

    allowed: bool
    capability_id: str
    reason: str | None = None
    required_plan: PlanTier | None = None
    current_plan: PlanTier | None = None
    missing_dependencies: tuple[str, ...] = ()


class SupervisorCapabilityGate:
    """
    Capability gate for Supervisor integration.

    This class provides a clean interface for the Supervisor (or any agent)
    to check capability availability before executing tasks.

    The Supervisor remains unaware of billing implementation details.
    """

    def __init__(
        self,
        capability_registry=None,
        license_manager=None,
    ):
        self._capability_registry = capability_registry or get_capability_registry()
        self._license_manager = license_manager or get_license_manager()

    def check_task_capabilities(
        self,
        organization_id: UUID,
        required_capabilities: list[str],
        enabled_capabilities: set[str] | None = None,
    ) -> dict[str, CapabilityGateResult]:
        """
        Check all capabilities required for a task.

        Args:
            organization_id: Organization to check for
            required_capabilities: List of capability IDs needed for the task
            enabled_capabilities: Set of explicitly enabled capability IDs for the org

        Returns:
            Dictionary mapping capability_id -> CapabilityGateResult
        """
        license_info = self._license_manager.get_license(organization_id)
        effective_plan = license_info.effective_plan

        results = {}
        for cap_id in required_capabilities:
            resolution = self._license_manager.check_capability(
                organization_id,
                cap_id,
                enabled_capabilities=enabled_capabilities,
            )

            results[cap_id] = CapabilityGateResult(
                allowed=resolution.available,
                capability_id=cap_id,
                reason=resolution.reason,
                required_plan=resolution.required_plan,
                current_plan=effective_plan,
                missing_dependencies=resolution.missing_dependencies,
            )

        return results

    def can_execute_task(
        self,
        organization_id: UUID,
        required_capabilities: list[str],
        enabled_capabilities: set[str] | None = None,
    ) -> tuple[bool, list[CapabilityGateResult]]:
        """
        Check if a task can be executed based on capabilities.

        Returns:
            Tuple of (all_allowed: bool, list of CapabilityGateResult for each capability)
        """
        results = self.check_task_capabilities(
            organization_id, required_capabilities, enabled_capabilities
        )

        all_allowed = all(r.allowed for r in results.values())
        failed = [r for r in results.values() if not r.allowed]

        return all_allowed, failed

    def get_required_capabilities_for_agent(self, agent_name: str) -> list[str]:
        """
        Get required capabilities for a specific specialist agent.

        Maps agent names to their required capabilities.
        """
        agent_capability_map = {
            "sql_agent": ["sql_engine"],
            "python_analysis_agent": ["python_engine"],
            "business_analyst_agent": ["sql_engine", "advanced_reasoning"],
            "visualization_agent": ["visualization_engine"],
            "report_agent": ["reports"],
            "recommendation_agent": ["advanced_reasoning"],
            "research_agent": ["research_engine"],
            "executive_strategy_agent": ["advanced_reasoning", "reports"],
        }
        return agent_capability_map.get(agent_name, [])

    def check_agent_execution(
        self,
        organization_id: UUID,
        agent_name: str,
        enabled_capabilities: set[str] | None = None,
    ) -> tuple[bool, list[CapabilityGateResult]]:
        """
        Check if a specific agent can execute for the organization.

        This is the main integration point for the Supervisor's task_router_node.
        """
        required_caps = self.get_required_capabilities_for_agent(agent_name)
        if not required_caps:
            # No specific capabilities required
            return True, []

        return self.can_execute_task(organization_id, required_caps, enabled_capabilities)

    def check_tool_capabilities(
        self,
        organization_id: UUID,
        tool_id: str,
        enabled_capabilities: set[str] | None = None,
    ) -> CapabilityGateResult:
        """
        Check if a specific tool can be invoked.

        Used by the ToolExecutor (already integrated there).
        """
        license_info = self._license_manager.get_license(organization_id)
        effective_plan = license_info.effective_plan

        resolution = self._license_manager.check_capability(
            organization_id,
            tool_id,
            enabled_capabilities=enabled_capabilities,
        )

        return CapabilityGateResult(
            allowed=resolution.available,
            capability_id=tool_id,
            reason=resolution.reason,
            required_plan=resolution.required_plan,
            current_plan=effective_plan,
            missing_dependencies=resolution.missing_dependencies,
        )


# Global instance for easy access
_supervisor_gate: SupervisorCapabilityGate | None = None


def get_supervisor_capability_gate() -> SupervisorCapabilityGate:
    """Get the global Supervisor capability gate instance."""
    global _supervisor_gate
    if _supervisor_gate is None:
        _supervisor_gate = SupervisorCapabilityGate()
    return _supervisor_gate


def reset_supervisor_capability_gate() -> None:
    """Reset the global gate (for testing)."""
    global _supervisor_gate
    _supervisor_gate = None