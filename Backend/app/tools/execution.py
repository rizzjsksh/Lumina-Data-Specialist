"""Tool execution engine.

The :class:`ToolExecutor` is the ONLY approved way for specialist agents to
invoke tools. It wraps every call in:

1. **Input validation** — rejects bad payloads before any I/O.
2. **Permission check** — intersects the caller's profile with the tool's
   :class:`~app.tools.base.ToolPermissions`.
3. **Timeout enforcement** — kills the call if it exceeds the tool's
   ``timeout`` setting.
4. **Retry with back-off** — re-attempts on transient failures up to the
   tool's ``retry_limit``.
5. **Structured logging** — emits a ``tool.executed`` event per attempt with
   tool id, attempt number, latency, and outcome.
6. **Standardized response** — always returns a
   :class:`~app.tools.schemas.ToolExecutionResult`, never raw tool output.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any
from uuid import UUID

from app.core.exceptions import (
    AppException,
    AuthorizationError,
    LLMError,
    ToolExecutionError,
    ValidationError,
)
from app.core.logging import get_logger
from app.tools.base import BaseTool, ToolOutput
from app.tools.permissions import (
    CallerProfile,
    assert_tool_permission,
    get_permission_resolver,
)
from app.tools.registry import get_registry
from app.tools.schemas import ToolExecutionResult

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Executor
# --------------------------------------------------------------------------- #


class ToolExecutor:
    """Single entry point for tool invocation.

    ``registry`` and ``permission_resolver`` are injected (with sensible
    defaults) so tests can substitute mocks.
    """

    def __init__(
        self,
        *,
        registry=None,
        permission_resolver=None,
    ) -> None:
        self._registry = registry or get_registry()
        self._perms = permission_resolver or get_permission_resolver()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def execute(
        self,
        tool_id: str,
        *,
        inputs: dict[str, Any],
        caller: CallerProfile,
        context: dict[str, Any] | None = None,
        version: str | None = None,
    ) -> ToolExecutionResult:
        """Run ``tool_id`` for ``caller`` with full safety guarantees.

        Returns a :class:`ToolExecutionResult` — check ``.success`` and
        ``.error`` before consuming ``.data``.
        """
        context = context or {}
        started = time.perf_counter()

        # 1. Resolve the tool from the registry
        try:
            tool = self._registry.get(tool_id, version=version)
        except AppException as exc:
            return self._fail(tool_id, exc, started, context)

        # 2. Permission gate
        try:
            assert_tool_permission(tool.permissions, caller, resolver=self._perms)
        except AuthorizationError as exc:
            return self._fail(tool_id, exc, started, context)

        # 2b. Platform & Licensing Layer - Capability check
        try:
            from app.platform.capabilities.registry import get_capability_registry
            from app.platform.licensing.manager import get_license_manager
            from app.platform.capabilities.models import PlanTier

            cap_registry = get_capability_registry()
            license_manager = get_license_manager()

            org_id = UUID(caller.organization_id)

            # Resolve the org's effective capabilities so dependency checks
            # work: the capability registry needs the set of capability IDs
            # the org has enabled (plan caps + org overrides − disables).
            org_available_caps = set(
                license_manager.get_available_capabilities(org_id)
            )

            # Check required capabilities
            if tool.required_capabilities:
                for cap_id in tool.required_capabilities:
                    resolution = license_manager.check_capability(
                        org_id, cap_id, enabled_capabilities=org_available_caps
                    )
                    if not resolution.available:
                        return self._fail(
                            tool_id,
                            AuthorizationError(
                                f"Required capability '{cap_id}' not available: {resolution.reason}",
                                details={
                                    "capability": cap_id,
                                    "reason": resolution.reason,
                                    "required_plan": resolution.required_plan.value if resolution.required_plan else None,
                                    "current_plan": resolution.current_plan.value if resolution.current_plan else None,
                                },
                            ),
                            started, context,
                        )

            # Check minimum plan
            if hasattr(tool, 'minimum_plan') and tool.minimum_plan:
                license_info = license_manager.get_license(org_id)
                caller_plan = PlanTier(license_info.effective_plan.value)
                required_plan = PlanTier(tool.minimum_plan)

                if not caller_plan.includes(required_plan):
                    return self._fail(
                        tool_id,
                        AuthorizationError(
                            f"Tool requires {required_plan.value} plan or higher (current: {caller_plan.value})",
                            details={
                                "required_plan": required_plan.value,
                                "current_plan": caller_plan.value,
                            },
                        ),
                        started, context,
                    )
        except ImportError as exc:
            # Platform layer not available — log so silent capability-bypass
            # doesn't hide a broken install or a typo in an import path.
            logger.warning(
                "platform.capability_check_unavailable",
                tool_id=tool_id,
                error=str(exc),
            )
        except Exception as exc:
            logger.warning("platform.capability_check_failed", tool_id=tool_id, error=str(exc))
            # Don't fail on platform check errors - log and continue

        # 3. Parse + validate input
        try:
            parsed = tool.parse_input(inputs)
            if not await tool.validate_input(parsed):
                raise ValidationError(
                    f"Tool '{tool_id}' rejected the provided input",
                    details={"inputs": inputs},
                )
        except AppException as exc:
            return self._fail(tool_id, exc, started, context)

        # 4. Execute with retry + timeout
        last_exc: Exception | None = None
        for attempt in range(tool.retry_limit + 1):
            try:
                result: ToolOutput = await asyncio.wait_for(
                    tool.execute(parsed, context=context),
                    timeout=tool.timeout,
                )

                # 5. Validate output
                if not await tool.validate_output(result):
                    raise ValidationError(
                        f"Tool '{tool_id}' produced invalid output",
                        details={"tool_id": tool_id},
                    )

                elapsed = round((time.perf_counter() - started) * 1000, 2)
                logger.info(
                    "tool.executed",
                    tool_id=tool_id, attempt=attempt,
                    elapsed_ms=elapsed, success=result.success,
                )
                return ToolExecutionResult(
                    tool_id=tool_id,
                    success=result.success,
                    data=result.data,
                    error=result.error,
                    retries_used=attempt,
                    elapsed_ms=elapsed,
                    metadata=result.metadata or {},
                )

            except asyncio.TimeoutError:
                last_exc = ToolExecutionError(
                    f"Tool '{tool_id}' timed out after {tool.timeout}s",
                    details={"timeout": tool.timeout, "attempt": attempt},
                )
                logger.warning(
                    "tool.timeout", tool_id=tool_id, attempt=attempt,
                    timeout=tool.timeout,
                )
            except AppException as exc:
                last_exc = exc
                logger.warning(
                    "tool.execution_error", tool_id=tool_id,
                    attempt=attempt, error=str(exc),
                )
            except Exception as exc:  # noqa: BLE001
                last_exc = ToolExecutionError(str(exc), details={"attempt": attempt})
                logger.warning(
                    "tool.unknown_error", tool_id=tool_id,
                    attempt=attempt, error=str(exc),
                )

            # Back-off (simple exponential — avoids extra deps)
            if attempt < tool.retry_limit:
                backoff = 0.5 * (2 ** attempt)
                await asyncio.sleep(backoff)

        return self._fail(tool_id, last_exc or ToolExecutionError("unknown"), started, context)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _fail(
        tool_id: str,
        exc: Exception,
        started: float,
        context: dict[str, Any],
    ) -> ToolExecutionResult:
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        logger.warning(
            "tool.failed",
            tool_id=tool_id, error=str(exc), elapsed_ms=elapsed,
            context=context,
        )
        return ToolExecutionResult(
            tool_id=tool_id,
            success=False,
            error=str(exc),
            elapsed_ms=elapsed,
            metadata={"context": context},
        )


# --------------------------------------------------------------------------- #
# Singleton
# --------------------------------------------------------------------------- #


_executor_singleton: ToolExecutor | None = None


def get_tool_executor() -> ToolExecutor:
    """Return the process-wide :class:`ToolExecutor`."""
    global _executor_singleton  # noqa: PLW0603
    if _executor_singleton is None:
        _executor_singleton = ToolExecutor()
    return _executor_singleton
