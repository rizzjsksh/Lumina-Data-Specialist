"""Capability Router.

Given a task handed down by the Supervisor, the :class:`CapabilityRouter`
maps the task description to one or more *capabilities* (e.g. ``sql_query``,
``chart_generation``), finds every registered tool that advertises those
capabilities, and selects the best one.

Scoring is intentionally **rule-based** (no LLM call) so the router stays
cheap and deterministic. The factors, in descending priority:

1. **Permission match** — discard tools the caller can't use.
2. **Platform capability match** — discard tools the org's plan doesn't allow.
3. **Health** — prefer healthy tools over degraded / unavailable ones.
4. **Version recency** — higher versions win.
5. **Affinity score** — an optional caller-provided hint (``ToolAffinity``)
   that nudges the router toward a preferred tool category or id.

If no tool survives the filter, ``selected_tool_id`` is ``None`` and the
Supervisor's error-recovery path can react.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from app.core.logging import get_logger
from app.tools.base import BaseTool
from app.tools.permissions import CallerProfile, get_permission_resolver
from app.tools.registry import get_registry
from app.tools.schemas import (
    CapabilityMatch,
    CapabilityResolution,
)

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Task classification contract
# --------------------------------------------------------------------------- #


@runtime_checkable
class TaskClassifier(Protocol):
    """Maps a free-text task description to a list of capability tags."""

    def classify(self, task_description: str) -> list[str]:
        ...


# --------------------------------------------------------------------------- #
# Affinity hint
# --------------------------------------------------------------------------- #


@dataclass
class ToolAffinity:
    """Optional weighting hint passed alongside the task.

    All fields default to "no preference" so the router still works when the
    Supervisor sends nothing.
    """

    preferred_tool_id: str | None = None
    preferred_category: str | None = None
    avoid_tool_ids: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Default classifier
# --------------------------------------------------------------------------- #


class KeywordTaskClassifier:
    """Simple keyword-based ``TaskClassifier``.

    A richer LLM-backed classifier can be plugged in later without changing
    the router — implement the :class:`TaskClassifier` Protocol.
    """

    KEYWORD_MAP: dict[str, list[str]] = {
        "sql": ["database", "sql_query"],
        "query": ["database", "sql_query"],
        "data": ["database", "sql_query"],
        "python": ["analytics", "python_analysis"],
        "statistic": ["analytics", "python_analysis"],
        "chart": ["visualization", "chart_generation"],
        "graph": ["visualization", "chart_generation"],
        "visual": ["visualization", "chart_generation"],
        "report": ["reporting", "report_generation"],
        "pdf": ["reporting", "pdf_generation"],
        "excel": ["reporting", "excel_generation"],
        "csv": ["files", "csv_processing"],
        "email": ["communication", "email_send"],
        "notify": ["communication", "email_send"],
        "research": ["research", "web_research"],
        "search": ["research", "web_research"],
        "memory": ["memory", "memory_store"],
        "remember": ["memory", "memory_store"],
        "rest": ["external_api", "rest_call"],
        "http": ["external_api", "rest_call"],
    }

    def classify(self, task_description: str) -> list[str]:
        """Return the unique set of capability tags that match the task."""
        text = task_description.lower()
        caps: set[str] = set()
        for keyword, tags in self.KEYWORD_MAP.items():
            if keyword in text:
                caps.update(tags)
        return sorted(caps) or ["unknown"]


# --------------------------------------------------------------------------- #
# CapabilityRouter
# --------------------------------------------------------------------------- #


class CapabilityRouter:
    """Select the best registered tool for a given task.

    The router is pure-function-ish: no side effects, no I/O beyond health
    probes. It depends on :class:`~app.tools.registry.ToolRegistry` and the
    :class:`~app.tools.permissions.PermissionResolver`, both injectable.
    """

    def __init__(
        self,
        *,
        registry=None,
        permission_resolver=None,
        classifier: TaskClassifier | None = None,
        license_manager=None,
    ) -> None:
        self._registry = registry or get_registry()
        self._perms = permission_resolver or get_permission_resolver()
        self._classifier = classifier or KeywordTaskClassifier()
        self._license_manager = license_manager

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def resolve(
        self,
        *,
        task_description: str,
        caller: CallerProfile,
        affinity: ToolAffinity | None = None,
    ) -> CapabilityResolution:
        """Map ``task_description`` to a single chosen tool id.

        Returns a :class:`CapabilityResolution` with the full match list and
        the selected winner. ``selected_tool_id`` is ``None`` if no tool
        survived permission / health filtering.
        """
        affinity = affinity or ToolAffinity()
        capabilities = self._classifier.classify(task_description)

        matches: list[CapabilityMatch] = []

        for capability in capabilities:
            candidates = self._registry.tools_for_capability(capability)
            scored = await self._score_candidates(
                candidates, capability, caller, affinity,
            )
            matches.extend(scored)

        # Deduplicate by tool_id, keeping the highest score
        best_per_tool: dict[str, CapabilityMatch] = {}
        for m in matches:
            existing = best_per_tool.get(m.tool_id)
            if existing is None or m.score > existing.score:
                best_per_tool[m.tool_id] = m

        ranked = sorted(best_per_tool.values(), key=lambda m: m.score, reverse=True)

        selected = ranked[0].tool_id if ranked else None
        fallback = ranked[1].tool_id if len(ranked) > 1 else None

        return CapabilityResolution(
            task_description=task_description,
            detected_capability=capabilities[0] if capabilities else "unknown",
            matches=ranked,
            selected_tool_id=selected,
            fallback_tool_id=fallback,
        )

    def select_tool_id(
        self, resolution: CapabilityResolution,
    ) -> str | None:
        """Convenience accessor — return ``selected_tool_id`` or ``None``."""
        return resolution.selected_tool_id

    # ------------------------------------------------------------------ #
    # Scoring
    # ------------------------------------------------------------------ #

    async def _score_candidate(
        self,
        tool: BaseTool,
        capability: str,
        caller: CallerProfile,
        affinity: ToolAffinity,
    ) -> CapabilityMatch | None:
        """Return a scored :class:`CapabilityMatch` or ``None`` if excluded."""
        # 1. Permission filter
        if not self._perms.check(tool.permissions, caller):
            return None

        # 1b. Platform & Licensing Layer - Capability check
        if self._license_manager:
            try:
                org_id = caller.organization_id
                if tool.required_capabilities:
                    for cap_id in tool.required_capabilities:
                        resolution = self._license_manager.check_capability(
                            org_id, cap_id, enabled_capabilities=set()
                        )
                        if not resolution.available:
                            logger.debug(
                                "platform.capability_denied",
                                tool_id=tool.tool_id,
                                capability=cap_id,
                                reason=resolution.reason,
                            )
                            return None
                # Check minimum plan
                if hasattr(tool, 'minimum_plan') and tool.minimum_plan:
                    from app.platform.capabilities.models import PlanTier
                    license_info = self._license_manager.get_license(org_id)
                    caller_plan = PlanTier(license_info.effective_plan.value)
                    required_plan = PlanTier(tool.minimum_plan)
                    if not caller_plan.includes(required_plan):
                        logger.debug(
                            "platform.plan_denied",
                            tool_id=tool.tool_id,
                            required=required_plan.value,
                            current=caller_plan.value,
                        )
                        return None
            except Exception as exc:
                logger.warning(
                    "platform.capability_check_failed",
                    tool_id=tool.tool_id,
                    error=str(exc),
                )
                # Don't fail on platform check errors - log and continue

        # 2. Affinity avoid list
        if tool.tool_id in affinity.avoid_tool_ids:
            return None

        # 3. Hard skip if caller requested a specific tool and this isn't it
        if affinity.preferred_tool_id and tool.tool_id != affinity.preferred_tool_id:
            return None

        score = 0.5  # baseline

        # 4. Health
        try:
            health = await tool.health()
            if health.status == "healthy":
                score += 0.25
            elif health.status == "degraded":
                score += 0.10
            else:
                return None  # unavailable — skip
        except Exception:  # noqa: BLE001
            return None

        # 5. Version recency — minor bonus, normalised 0..0.10
        try:
            parts = tool.version.split(".")
            major = int(parts[0]) if parts else 0
            score += min(major * 0.02, 0.10)
        except (ValueError, IndexError):
            pass

        # 6. Category affinity
        if affinity.preferred_category and tool.category == affinity.preferred_category:
            score += 0.15

        # 7. Explicit tool preference
        if affinity.preferred_tool_id and tool.tool_id == affinity.preferred_tool_id:
            score += 0.30

        return CapabilityMatch(
            capability=capability,
            tool_id=tool.tool_id,
            tool_name=tool.name,
            score=round(score, 3),
        )

    async def _score_candidates(
        self,
        candidates: list[BaseTool],
        capability: str,
        caller: CallerProfile,
        affinity: ToolAffinity,
    ) -> list[CapabilityMatch]:
        import asyncio
        tasks = [
            self._score_candidate(tool, capability, caller, affinity)
            for tool in candidates
        ]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return [m for m in results if m is not None]


# --------------------------------------------------------------------------- #
# Singleton
# --------------------------------------------------------------------------- #


_capability_router_singleton: CapabilityRouter | None = None


def get_capability_router() -> CapabilityRouter:
    """Return the process-wide :class:`CapabilityRouter`."""
    global _capability_router_singleton  # noqa: PLW0603
    if _capability_router_singleton is None:
        _capability_router_singleton = CapabilityRouter()
    return _capability_router_singleton
