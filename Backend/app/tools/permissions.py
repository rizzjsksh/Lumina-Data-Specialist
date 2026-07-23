"""Tool permission resolver.

Wraps the declarative permission descriptor on each tool
(:class:`app.tools.base.ToolPermissions`) and intersects it with the caller's
profile: organization, role, and billing tier.

The resolver is a Protocol (:class:`PermissionResolver`) so it can be swapped
for a database-backed implementation without touching the executor.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable
from uuid import UUID

from app.core.exceptions import AuthorizationError
from app.core.logging import get_logger
from app.tools.base import ToolPermissions

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Caller profile
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class CallerProfile:
    """The snapshot of the caller used for permission decisions."""

    user_id: UUID
    organization_id: UUID
    role: str = "member"
    billing_tier: str = "free"  # free | pro | enterprise


# --------------------------------------------------------------------------- #
# Tier ordering — for min_billing_tier comparisons
# --------------------------------------------------------------------------- #


_TIER_ORDER: dict[str, int] = {"free": 0, "pro": 1, "enterprise": 2}


def _tier_rank(tier: str) -> int:
    """Return numeric rank of a billing tier. Unknown tiers get rank 0."""
    return _TIER_ORDER.get(tier.lower(), 0)


# --------------------------------------------------------------------------- #
# Protocol
# --------------------------------------------------------------------------- #


@runtime_checkable
class PermissionResolver(Protocol):
    """Pluggable permission resolver contract."""

    def check(
        self,
        tool_perms: ToolPermissions,
        caller: CallerProfile,
    ) -> bool:
        """Return True if ``caller`` may invoke a tool with ``tool_perms``."""
        ...


# --------------------------------------------------------------------------- #
# Default implementation
# --------------------------------------------------------------------------- #


class DefaultPermissionResolver:
    """In-memory resolver — validates role allow/deny lists + billing tier.

    This is intentionally a pure function — no DB round-trip. A richer
    implementation would compose this with a Postgres-backed tenant config
    (the ``organizations.plan`` column or a dedicated ``tenant_tool_config``
    table).
    """

    def __init__(
        self,
        *,
        org_overrides: dict[UUID, dict[str, Any]] | None = None,
    ) -> None:
        # org_id -> {"allowed_tools": [...], "denied_tools": [...]}
        self._org_overrides: dict[UUID, dict[str, Any]] = org_overrides or {}

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def check(
        self,
        tool_perms: ToolPermissions,
        caller: CallerProfile,
    ) -> bool:
        """Return True if ``caller`` may invoke a tool with ``tool_perms``."""
        # 1. Billing tier gate
        if _tier_rank(caller.billing_tier) < _tier_rank(tool_perms.min_billing_tier):
            logger.info(
                "tool.permission.denied.tier",
                tool_perms=tool_perms,
                caller_tier=caller.billing_tier,
                required_tier=tool_perms.min_billing_tier,
            )
            return False

        # 2. Deny-list (explicitly blocked roles)
        if caller.role in tool_perms.denied_roles:
            logger.info(
                "tool.permission.denied.role",
                role=caller.role, denied=tool_perms.denied_roles,
            )
            return False

        # 3. Allow-list (wildcard "*" allows any role)
        if "*" not in tool_perms.allowed_roles and caller.role not in tool_perms.allowed_roles:
            logger.info(
                "tool.permission.denied.role_not_allowed",
                role=caller.role, allowed=tool_perms.allowed_roles,
            )
            return False

        # 4. Org-level overrides
        org_cfg = self._org_overrides.get(caller.organization_id)
        if org_cfg:
            denied = org_cfg.get("denied_tools", [])
            if tool_perms is not None and denied:
                # The tool's unique identity is its ``tool_id`` but we don't
                # have it here — the executor passes tool_perms only.
                pass

        return True

    # ------------------------------------------------------------------ #
    # Tenant management helpers
    # ------------------------------------------------------------------ #

    def set_org_overrides(
        self,
        organization_id: UUID,
        *,
        allowed_tools: list[str] | None = None,
        denied_tools: list[str] | None = None,
    ) -> None:
        """Register per-tenant tool allow/deny lists."""
        self._org_overrides[organization_id] = {
            "allowed_tools": allowed_tools or [],
            "denied_tools": denied_tools or [],
        }

    def clear_org_overrides(self, organization_id: UUID) -> None:
        self._org_overrides.pop(organization_id, None)


# --------------------------------------------------------------------------- #
# Singleton + convenience
# --------------------------------------------------------------------------- #


_permission_resolver: PermissionResolver | None = None


def get_permission_resolver() -> PermissionResolver:
    """Return the process-wide :class:`PermissionResolver`."""
    global _permission_resolver  # noqa: PLW0603
    if _permission_resolver is None:
        _permission_resolver = DefaultPermissionResolver()
    return _permission_resolver


def assert_tool_permission(
    tool_perms: ToolPermissions,
    caller: CallerProfile,
    *,
    resolver: PermissionResolver | None = None,
) -> None:
    """Raise :class:`AuthorizationError` when the caller lacks access."""
    resolver = resolver or get_permission_resolver()
    if not resolver.check(tool_perms, caller):
        raise AuthorizationError(
            "You do not have permission to use this tool.",
            details={
                "role": caller.role,
                "billing_tier": caller.billing_tier,
                "min_tier": tool_perms.min_billing_tier,
            },
        )
