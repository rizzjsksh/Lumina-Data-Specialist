"""
Supervisor Capability Integration.

Provides pre-execution capability checks for the Supervisor's task dispatch.
This allows the Platform Layer to gate features without modifying Supervisor logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.agents.state import AgentState, TaskTicket
from app.core.exceptions import AuthorizationError
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class CapabilityCheckResult:
    """Result of a capability check."""

    allowed: bool
    capability_id: str | None = None
    reason: str | None = None
    required_plan: str | None = None
    current_plan: str | None = None


# Map specialist agents to required capabilities
AGENT_REQUIRED_CAPABILITIES: dict[str, list[str]] = {
    "sql_agent": ["sql_engine"],
    "python_analysis_agent": ["python_engine"],
    "business_analyst_agent": [],
    "visualization_agent": ["visualization_engine"],
    "report_agent": ["reports"],
    "recommendation_agent": [],
    "research_agent": ["research_engine"],
    "executive_strategy_agent": ["advanced_reasoning"],
}

# Map specialist agents to minimum plan
AGENT_MINIMUM_PLAN: dict[str, str] = {
    "sql_agent": "starter",
    "python_analysis_agent": "professional",
    "business_analyst_agent": "starter",
    "visualization_agent": "starter",
    "report_agent": "starter",
    "recommendation_agent": "starter",
    "research_agent": "professional",
    "executive_strategy_agent": "professional",
}


async def check_task_capabilities(
    state: AgentState,
    task: TaskTicket,
) -> CapabilityCheckResult:
    """
    Check if the organization has the required capabilities for a task.

    This is called BEFORE task execution to gate features based on plan.

    Args:
        state: The current AgentState containing organization_id, user_id, etc.
        task: The TaskTicket with assigned_agent and description

    Returns:
        CapabilityCheckResult with allowed status and details if denied
    """
    try:
        from app.platform.licensing.manager import get_license_manager
        from app.platform.capabilities.models import PlanTier
        from uuid import UUID

        org_id = UUID(state.get("organization_id", ""))
        agent_name = task.assigned_agent

        license_manager = get_license_manager()
        license_info = license_manager.get_license(org_id)
        effective_plan = license_info.effective_plan

        # Check required capabilities for this agent
        required_caps = AGENT_REQUIRED_CAPABILITIES.get(agent_name, [])

        for cap_id in required_caps:
            resolution = license_manager.check_capability(
                org_id, cap_id, enabled_capabilities=set()
            )
            if not resolution.available:
                return CapabilityCheckResult(
                    allowed=False,
                    capability_id=cap_id,
                    reason=resolution.reason,
                    required_plan=resolution.required_plan.value if resolution.required_plan else None,
                    current_plan=effective_plan.value,
                )

        # Check minimum plan for this agent
        min_plan_str = AGENT_MINIMUM_PLAN.get(agent_name, "starter")
        min_plan = PlanTier(min_plan_str)
        if not effective_plan.includes(min_plan):
            return CapabilityCheckResult(
                allowed=False,
                capability_id=agent_name,
                reason=f"Agent '{agent_name}' requires {min_plan.value} plan or higher",
                required_plan=min_plan.value,
                current_plan=effective_plan.value,
            )

        return CapabilityCheckResult(allowed=True)

    except Exception as exc:
        logger.warning(
            "supervisor.capability_check_failed",
            agent=task.assigned_agent,
            error=str(exc),
        )
        # On platform layer errors, allow execution (fail-open for resilience)
        return CapabilityCheckResult(allowed=True)


async def dispatch_with_capability_check(
    task: TaskTicket,
    state: AgentState,
) -> tuple[dict[str, Any], str]:
    """
    Dispatch a task with pre-execution capability check.

    This wraps the original dispatch() to add capability gating.
    If capabilities are missing, returns a structured error instead of executing.

    Args:
        task: The TaskTicket to execute
        state: The AgentState containing organization context

    Returns:
        (outputs, message) tuple

    Raises:
        AuthorizationError: If capabilities are not available
    """
    from app.agents.specialists import dispatch as original_dispatch

    # Check capabilities before execution
    check_result = await check_task_capabilities(state, task)

    if not check_result.allowed:
        error_msg = (
            f"Capability '{check_result.capability_id}' not available: "
            f"{check_result.reason} "
            f"(required: {check_result.required_plan}, current: {check_result.current_plan})"
        )
        logger.warning(
            "supervisor.capability_denied",
            agent=task.assigned_agent,
            capability=check_result.capability_id,
            reason=check_result.reason,
            required_plan=check_result.required_plan,
            current_plan=check_result.current_plan,
        )
        raise AuthorizationError(
            error_msg,
            details={
                "capability": check_result.capability_id,
                "reason": check_result.reason,
                "required_plan": check_result.required_plan,
                "current_plan": check_result.current_plan,
            },
        )

    # Capabilities available - proceed with original dispatch
    return await original_dispatch(task, state)