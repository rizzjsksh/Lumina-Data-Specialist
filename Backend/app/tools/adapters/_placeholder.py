"""Shared base for adapter-style placeholder tools.

Concrete placeholders subclass :class:`PlaceholderTool` and only need to set
identity metadata + capability tags; the heavy lifting (validation, health,
execute defaults) lives here. As each tool's real implementation lands it can
move its logic into its own ``execute``/``validate_input``/``health`` methods.
"""

from __future__ import annotations

from typing import Any

from app.tools.base import (
    BaseTool,
    ToolHealth,
    ToolInput,
    ToolOutput,
    ToolPermissions,
    ToolStatus,
)


class PlaceholderTool(BaseTool):
    """Default base for placeholder tools.

    Subclasses set identity class attributes and may override
    :meth:`_placeholder_execute` to customise the no-op response payload.
    """

    permissions: ToolPermissions = ToolPermissions(allowed_roles=["*"])

    # ------------------------------------------------------------------ #
    # Defaults — every placeholder returns a structured "not implemented" so
    # the Supervisor can still see that the tool *did* run.
    # ------------------------------------------------------------------ #

    async def execute(
        self, params: ToolInput, *, context: dict[str, Any] | None = None
    ) -> ToolOutput:
        payload = await self._placeholder_execute(params, context=context or {})
        return ToolOutput(success=True, data=payload, metadata={"placeholder": True})

    async def validate_input(self, params: ToolInput) -> bool:
        return True

    async def validate_output(self, result: ToolOutput) -> bool:
        return isinstance(result, ToolOutput)

    async def health(self) -> ToolHealth:
        return ToolHealth(status="healthy", details={"placeholder": True})

    # ------------------------------------------------------------------ #
    # Hook
    # ------------------------------------------------------------------ #

    async def _placeholder_execute(
        self, params: ToolInput, *, context: dict[str, Any]
    ) -> Any:
        return {"message": "Placeholder — not yet implemented.", "params": params.model_dump()}
