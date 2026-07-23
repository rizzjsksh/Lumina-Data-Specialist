"""
License Manager - Handles plan loading, capability gating, upgrades/downgrades,
trial management, and future billing integration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any
from uuid import UUID

from app.platform.capabilities.models import PlanTier
from app.platform.capabilities.registry import (
    CapabilityRegistry,
    CapabilityResolution,
    get_capability_registry,
)


class LicenseStatus(str, Enum):
    """License status enumeration."""

    ACTIVE = "active"
    TRIAL = "trial"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"
    GRACE_PERIOD = "grace_period"


class LicenseError(Exception):
    """Base exception for license operations."""

    def __init__(self, message: str, code: str = "license_error"):
        super().__init__(message)
        self.code = code


class PlanNotFoundError(LicenseError):
    """Requested plan does not exist."""

    def __init__(self, plan: PlanTier):
        super().__init__(f"Plan '{plan.value}' not found", code="plan_not_found")


class UpgradeNotAllowedError(LicenseError):
    """Upgrade not permitted (e.g., trial to enterprise)."""

    def __init__(self, from_plan: PlanTier, to_plan: PlanTier):
        super__(
            f"Cannot upgrade from {from_plan.value} to {to_plan.value}",
            code="upgrade_not_allowed",
        )


class DowngradeNotAllowedError(LicenseError):
    """Downgrade would violate commitments or active features."""

    def __init__(self, reason: str):
        super().__init__(reason, code="downgrade_not_allowed")


@dataclass(frozen=True, slots=True)
class LicenseInfo:
    """
    Complete license information for an organization.

    This is the single source of truth for capability gating.
    """

    organization_id: UUID
    plan: PlanTier
    status: LicenseStatus
    trial_ends_at: datetime | None = None
    subscription_ends_at: datetime | None = None
    grace_period_ends_at: datetime | None = None
    billing_cycle: str = "monthly"  # monthly, yearly
    seats: int = 1
    used_seats: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_active(self) -> bool:
        """Check if license is currently active."""
        return self.status in (LicenseStatus.ACTIVE, LicenseStatus.TRIAL)

    @property
    def is_trial(self) -> bool:
        """Check if on trial."""
        return self.status == LicenseStatus.TRIAL

    @property
    def is_expired(self) -> bool:
        """Check if license has expired."""
        if self.status in (LicenseStatus.EXPIRED, LicenseStatus.CANCELLED):
            return True
        if self.trial_ends_at and datetime.now(timezone.utc) > self.trial_ends_at:
            return True
        if self.subscription_ends_at and datetime.now(timezone.utc) > self.subscription_ends_at:
            return True
        return False

    @property
    def effective_plan(self) -> PlanTier:
        """Get effective plan considering expiration."""
        if self.is_expired and self.status != LicenseStatus.GRACE_PERIOD:
            return PlanTier.STARTER  # Fallback to minimal
        return self.plan

    @property
    def days_remaining(self) -> int | None:
        """Days until trial/subscription ends."""
        now = datetime.now(timezone.utc)
        if self.trial_ends_at:
            delta = self.trial_ends_at - now
            return max(0, delta.days)
        if self.subscription_ends_at:
            delta = self.subscription_ends_at - now
            return max(0, delta.days)
        return None

    def to_dict(self) -> dict[str, Any]:
        """Serialize for API response."""
        return {
            "organization_id": str(self.organization_id),
            "plan": self.plan.value,
            "status": self.status.value,
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "subscription_ends_at": self.subscription_ends_at.isoformat() if self.subscription_ends_at else None,
            "grace_period_ends_at": self.grace_period_ends_at.isoformat() if self.grace_period_ends_at else None,
            "billing_cycle": self.billing_cycle,
            "seats": self.seats,
            "used_seats": self.used_seats,
            "is_active": self.is_active,
            "is_trial": self.is_trial,
            "is_expired": self.is_expired,
            "days_remaining": self.days_remaining,
            "effective_plan": self.effective_plan.value,
            "metadata": self.metadata,
        }


@dataclass(frozen=True, slots=True)
class PlanDefinition:
    """Plan definition with capability mapping and limits."""

    tier: PlanTier
    name: str
    description: str
    monthly_price_usd: float | None = None
    yearly_price_usd: float | None = None
    capabilities: tuple[str, ...] = field(default_factory=tuple)  # Capability IDs
    limits: dict[str, Any] = field(default_factory=dict)  # e.g., max_users, max_queries, storage_gb
    features: dict[str, Any] = field(default_factory=dict)  # Feature flags
    stripe_price_id: str | None = None  # For future billing integration

    def to_dict(self) -> dict[str, Any]:
        return {
            "tier": self.tier.value,
            "name": self.name,
            "description": self.description,
            "monthly_price_usd": self.monthly_price_usd,
            "yearly_price_usd": self.yearly_price_usd,
            "capabilities": list(self.capabilities),
            "limits": self.limits,
            "features": self.features,
        }


# Plan definitions - CONFIGURATION DRIVEN
PLAN_DEFINITIONS: dict[PlanTier, PlanDefinition] = {
    PlanTier.STARTER: PlanDefinition(
        tier=PlanTier.STARTER,
        name="Starter",
        description="For small teams getting started with AI analytics",
        monthly_price_usd=49.0,
        yearly_price_usd=490.0,
        capabilities=(
            "chat",
            "dashboard",
            "reports",
            "csv_upload",
            "excel_upload",
            "sql_engine",
            "visualization_engine",
        ),
        limits={
            "max_users": 5,
            "max_queries_per_month": 500,
            "max_storage_gb": 10,
            "max_data_sources": 3,
            "max_scheduled_reports": 0,
            "api_rate_limit": "100/min",
        },
        features={
            "sso": False,
            "audit_logs": False,
            "custom_roles": False,
            "dedicated_support": False,
            "data_residency": False,
        },
    ),
    PlanTier.PROFESSIONAL: PlanDefinition(
        tier=PlanTier.PROFESSIONAL,
        name="Professional",
        description="For growing teams needing advanced analytics",
        monthly_price_usd=199.0,
        yearly_price_usd=1990.0,
        capabilities=(
            "chat",
            "dashboard",
            "reports",
            "csv_upload",
            "excel_upload",
            "pdf_upload",
            "sql_engine",
            "python_engine",
            "research_engine",
            "visualization_engine",
            "warehouse_connectors",
            "rag",
            "api_access",
            "scheduled_reports",
            "notifications",
            "custom_dashboards",
            "advanced_reasoning",
        ),
        limits={
            "max_users": 25,
            "max_queries_per_month": 10000,
            "max_storage_gb": 100,
            "max_data_sources": 10,
            "max_scheduled_reports": 20,
            "api_rate_limit": "1000/min",
        },
        features={
            "sso": False,
            "audit_logs": False,
            "custom_roles": False,
            "dedicated_support": True,
            "data_residency": False,
        },
    ),
    PlanTier.ENTERPRISE: PlanDefinition(
        tier=PlanTier.ENTERPRISE,
        name="Enterprise",
        description="For organizations with advanced security and compliance needs",
        monthly_price_usd=None,  # Custom pricing
        yearly_price_usd=None,
        capabilities=(
            "chat",
            "dashboard",
            "reports",
            "csv_upload",
            "excel_upload",
            "pdf_upload",
            "sql_engine",
            "python_engine",
            "research_engine",
            "visualization_engine",
            "warehouse_connectors",
            "rag",
            "graph_memory",
            "autonomous_agents",
            "sandbox_execution",
            "advanced_reasoning",
            "audit_logs",
            "rbac",
            "compliance",
            "api_access",
            "scheduled_reports",
            "notifications",
            "custom_dashboards",
        ),
        limits={
            "max_users": -1,  # Unlimited
            "max_queries_per_month": -1,
            "max_storage_gb": -1,
            "max_data_sources": -1,
            "max_scheduled_reports": -1,
            "api_rate_limit": "10000/min",
        },
        features={
            "sso": True,
            "audit_logs": True,
            "custom_roles": True,
            "dedicated_support": True,
            "data_residency": True,
        },
    ),
    PlanTier.TRIAL: PlanDefinition(
        tier=PlanTier.TRIAL,
        name="Free Trial",
        description="14-day full-featured trial",
        monthly_price_usd=0.0,
        yearly_price_usd=0.0,
        capabilities=(
            "chat",
            "dashboard",
            "reports",
            "csv_upload",
            "excel_upload",
            "pdf_upload",
            "sql_engine",
            "python_engine",
            "research_engine",
            "visualization_engine",
            "warehouse_connectors",
            "rag",
            "api_access",
            "scheduled_reports",
            "notifications",
            "custom_dashboards",
            "advanced_reasoning",
        ),
        limits={
            "max_users": 5,
            "max_queries_per_month": 500,
            "max_storage_gb": 10,
            "max_data_sources": 3,
            "max_scheduled_reports": 5,
            "api_rate_limit": "100/min",
        },
        features={
            "sso": False,
            "audit_logs": False,
            "custom_roles": False,
            "dedicated_support": False,
            "data_residency": False,
        },
    ),
}


class LicenseManager:
    """
    License Manager - Central authority for plan and capability management.

    Responsibilities:
    - Load organization license/plan
    - Check capability availability
    - Handle plan upgrades/downgrades
    - Manage trial periods
    - Handle expired licenses
    - Enforce limits and quotas
    - Future: billing integration (Stripe, etc.)
    """

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
    ):
        self._capability_registry = capability_registry or get_capability_registry()
        self._license_cache: dict[str, LicenseInfo] = {}  # In-memory cache, replace with Redis in production
        self._cache_lock = threading.Lock()

    # --- License Loading ---

    def load_license(self, organization_id: UUID) -> LicenseInfo:
        """
        Load license for organization.

        In production, this would fetch from database + cache.
        For now, returns a default trial license.
        """
        cache_key = str(organization_id)
        with self._cache_lock:
            if cache_key in self._license_cache:
                return self._license_cache[cache_key]

            # TODO: Replace with actual database lookup
            # For now, create a default trial license
            license_info = LicenseInfo(
                organization_id=organization_id,
                plan=PlanTier.TRIAL,
                status=LicenseStatus.TRIAL,
                trial_ends_at=datetime.now(timezone.utc) + timedelta(days=14),
                seats=5,
                used_seats=1,
            )
            self._license_cache[cache_key] = license_info
            return license_info

    def get_license(self, organization_id: UUID) -> LicenseInfo:
        """Get current license (from cache or load)."""
        return self.load_license(organization_id)

    def invalidate_cache(self, organization_id: UUID) -> None:
        """Invalidate license cache for organization."""
        self._license_cache.pop(str(organization_id), None)

    # --- Capability Gating ---

    def check_capability(
        self,
        organization_id: UUID,
        capability_id: str,
        enabled_capabilities: set[str] | None = None,
    ) -> CapabilityResolution:
        """
        Check if a capability is available for an organization.

        This is the primary gating function used by tools, APIs, and the Supervisor.
        """
        license_info = self.get_license(organization_id)
        effective_plan = license_info.effective_plan

        # Check capability registry
        resolution = self._capability_registry.check_availability(
            capability_id=capability_id,
            org_plan=effective_plan,
            org_id=str(organization_id),
            enabled_capabilities=enabled_capabilities,
        )

        # Add license context
        if not resolution.available and resolution.reason:
            if "plan" in resolution.reason.lower():
                resolution = CapabilityResolution(
                    capability_id=resolution.capability_id,
                    available=False,
                    reason=f"{resolution.reason} (current: {effective_plan.value})",
                    required_plan=resolution.required_plan,
                    current_plan=effective_plan,
                    missing_dependencies=resolution.missing_dependencies,
                )

        return resolution

    def check_capabilities(
        self,
        organization_id: UUID,
        capability_ids: list[str],
        enabled_capabilities: set[str] | None = None,
    ) -> dict[str, CapabilityResolution]:
        """Check multiple capabilities at once."""
        return {
            cap_id: self.check_capability(organization_id, cap_id, enabled_capabilities)
            for cap_id in capability_ids
        }

    def get_available_capabilities(
        self,
        organization_id: UUID,
        enabled_capabilities: set[str] | None = None,
    ) -> list[str]:
        """Get list of all available capability IDs for an organization."""
        license_info = self.get_license(organization_id)
        effective_plan = license_info.effective_plan

        all_caps = self._capability_registry.get_capabilities_for_plan(effective_plan)
        available = []

        for cap in all_caps:
            resolution = self.check_capability(organization_id, cap.id, enabled_capabilities)
            if resolution.available:
                available.append(cap.id)

        return available

    # --- Plan Management ---

    def get_plan_definition(self, plan: PlanTier) -> PlanDefinition:
        """Get plan definition by tier."""
        if plan not in PLAN_DEFINITIONS:
            raise PlanNotFoundError(plan)
        return PLAN_DEFINITIONS[plan]

    def list_plans(self) -> list[PlanDefinition]:
        """List all available plans."""
        return list(PLAN_DEFINITIONS.values())

    def can_upgrade(self, from_plan: PlanTier, to_plan: PlanTier) -> bool:
        """Check if upgrade is allowed."""
        # Trial can upgrade to any paid plan
        if from_plan == PlanTier.TRIAL:
            return to_plan in (PlanTier.STARTER, PlanTier.PROFESSIONAL, PlanTier.ENTERPRISE)

        # Paid plans can upgrade to higher tiers
        return to_plan.hierarchy_rank() > from_plan.hierarchy_rank()

    def can_downgrade(self, from_plan: PlanTier, to_plan: PlanTier) -> bool:
        """Check if downgrade is allowed."""
        # Can always downgrade to lower tier (with validation)
        return to_plan.hierarchy_rank() < from_plan.hierarchy_rank()

    def upgrade_plan(
        self,
        organization_id: UUID,
        new_plan: PlanTier,
        billing_cycle: str = "monthly",
        seats: int | None = None,
    ) -> LicenseInfo:
        """
        Upgrade organization to a new plan.

        Args:
            organization_id: Organization to upgrade
            new_plan: Target plan tier
            billing_cycle: "monthly" or "yearly"
            seats: Number of seats (for per-seat plans)

        Returns:
            Updated LicenseInfo

        Raises:
            UpgradeNotAllowedError: If upgrade path is invalid
            PlanNotFoundError: If plan doesn't exist
        """
        current = self.get_license(organization_id)
        current_plan = current.plan

        if not self.can_upgrade(current_plan, new_plan):
            raise UpgradeNotAllowedError(current_plan, new_plan)

        # Get plan definition for validation
        plan_def = self.get_plan_definition(new_plan)

        # Validate seats
        if seats is not None:
            max_seats = plan_def.limits.get("max_users", -1)
            if max_seats > 0 and seats > max_seats:
                raise LicenseError(
                    f"Plan {new_plan.value} supports maximum {max_seats} seats",
                    code="seat_limit_exceeded",
                )

        # Create updated license
        updated = LicenseInfo(
            organization_id=organization_id,
            plan=new_plan,
            status=LicenseStatus.ACTIVE,
            subscription_ends_at=None,  # Set by billing system
            billing_cycle=billing_cycle,
            seats=seats or current.seats,
            used_seats=current.used_seats,
            metadata={**current.metadata, "upgraded_from": current_plan.value, "upgraded_at": datetime.now(timezone.utc).isoformat()},
        )

        self._license_cache[str(organization_id)] = updated
        return updated

    def downgrade_plan(
        self,
        organization_id: UUID,
        new_plan: PlanTier,
        billing_cycle: str = "monthly",
    ) -> LicenseInfo:
        """
        Downgrade organization to a lower plan.

        Args:
            organization_id: Organization to downgrade
            new_plan: Target plan tier
            billing_cycle: "monthly" or "yearly"

        Returns:
            Updated LicenseInfo

        Raises:
            DowngradeNotAllowedError: If downgrade would violate active features
            PlanNotFoundError: If plan doesn't exist
        """
        current = self.get_license(organization_id)
        current_plan = current.plan

        if not self.can_downgrade(current_plan, new_plan):
            raise DowngradeNotAllowedError(f"Cannot downgrade from {current_plan.value} to {new_plan.value}")

        # Check if any active capabilities would be lost
        new_plan_caps = set(self.get_plan_definition(new_plan).capabilities)
        current_caps = set(self.get_available_capabilities(organization_id))

        lost_caps = current_caps - new_plan_caps
        if lost_caps:
            # Check if any lost capabilities are "critical" (have active data)
            critical_lost = [c for c in lost_caps if c in ("audit_logs", "rbac", "graph_memory", "sandbox_execution")]
            if critical_lost:
                raise DowngradeNotAllowedError(
                    f"Downgrade would disable critical capabilities: {', '.join(critical_lost)}. "
                    "Please disable these features first."
                )

        updated = LicenseInfo(
            organization_id=organization_id,
            plan=new_plan,
            status=LicenseStatus.ACTIVE,
            subscription_ends_at=None,
            billing_cycle=billing_cycle,
            seats=current.seats,
            used_seats=current.used_seats,
            metadata={**current.metadata, "downgraded_from": current_plan.value, "downgraded_at": datetime.now(timezone.utc).isoformat()},
        )

        self._license_cache[str(organization_id)] = updated
        return updated

    def start_trial(
        self,
        organization_id: UUID,
        trial_days: int = 14,
        plan: PlanTier = PlanTier.TRIAL,
    ) -> LicenseInfo:
        """Start a trial for an organization."""
        trial_ends = datetime.now(timezone.utc) + timedelta(days=trial_days)

        license_info = LicenseInfo(
            organization_id=organization_id,
            plan=plan,
            status=LicenseStatus.TRIAL,
            trial_ends_at=trial_ends,
            seats=5,
            used_seats=1,
            metadata={"trial_started_at": datetime.now(timezone.utc).isoformat()},
        )

        self._license_cache[str(organization_id)] = license_info
        return license_info

    def extend_trial(self, organization_id: UUID, additional_days: int) -> LicenseInfo:
        """Extend trial period."""
        current = self.get_license(organization_id)
        if current.status != LicenseStatus.TRIAL:
            raise LicenseError("Organization is not on a trial", code="not_on_trial")

        new_trial_ends = current.trial_ends_at
        if new_trial_ends:
            from datetime import timedelta
            new_trial_ends = new_trial_ends + timedelta(days=additional_days)
        else:
            new_trial_ends = datetime.now(timezone.utc).replace(day=additional_days)

        updated = LicenseInfo(
            organization_id=organization_id,
            plan=current.plan,
            status=LicenseStatus.TRIAL,
            trial_ends_at=new_trial_ends,
            seats=current.seats,
            used_seats=current.used_seats,
            metadata=current.metadata,
        )

        self._license_cache[str(organization_id)] = updated
        return updated

    def convert_trial_to_paid(
        self,
        organization_id: UUID,
        plan: PlanTier,
        billing_cycle: str = "monthly",
    ) -> LicenseInfo:
        """Convert trial to paid plan."""
        current = self.get_license(organization_id)
        if current.status != LicenseStatus.TRIAL:
            raise LicenseError("Organization is not on a trial", code="not_on_trial")

        return self.upgrade_plan(organization_id, plan, billing_cycle)

    # --- Expiration Handling ---

    def check_expiration(self, organization_id: UUID) -> LicenseInfo:
        """Check and update license status for expiration."""
        license_info = self.get_license(organization_id)

        if license_info.is_expired:
            if license_info.status == LicenseStatus.TRIAL:
                # Trial expired -> revert to starter (or suspend)
                updated = LicenseInfo(
                    organization_id=organization_id,
                    plan=PlanTier.STARTER,
                    status=LicenseStatus.EXPIRED,
                    seats=license_info.seats,
                    used_seats=license_info.used_seats,
                    metadata={**license_info.metadata, "expired_at": datetime.now(timezone.utc).isoformat()},
                )
                self._license_cache[str(organization_id)] = updated
                return updated

            elif license_info.status == LicenseStatus.ACTIVE:
                # Paid subscription expired -> grace period
                grace_ends = datetime.now(timezone.utc).replace(day=7)  # 7-day grace
                updated = LicenseInfo(
                    organization_id=organization_id,
                    plan=license_info.plan,
                    status=LicenseStatus.GRACE_PERIOD,
                    grace_period_ends_at=grace_ends,
                    seats=license_info.seats,
                    used_seats=license_info.used_seats,
                    metadata={**license_info.metadata, "grace_started_at": datetime.now(timezone.utc).isoformat()},
                )
                self._license_cache[str(organization_id)] = updated
                return updated

        return license_info

    def renew_subscription(
        self,
        organization_id: UUID,
        new_period_end: datetime,
    ) -> LicenseInfo:
        """Renew subscription (called by billing webhook)."""
        current = self.get_license(organization_id)

        updated = LicenseInfo(
            organization_id=organization_id,
            plan=current.plan,
            status=LicenseStatus.ACTIVE,
            subscription_ends_at=new_period_end,
            grace_period_ends_at=None,
            seats=current.seats,
            used_seats=current.used_seats,
            metadata=current.metadata,
        )

        self._license_cache[str(organization_id)] = updated
        return updated

    # --- Limits & Quotas ---

    def get_limit(self, organization_id: UUID, limit_name: str) -> Any:
        """Get a specific limit for the organization's plan."""
        license_info = self.get_license(organization_id)
        plan_def = self.get_plan_definition(license_info.effective_plan)
        return plan_def.limits.get(limit_name)

    def check_limit(self, organization_id: UUID, limit_name: str, current_usage: int) -> bool:
        """Check if current usage is within limit."""
        limit = self.get_limit(organization_id, limit_name)
        if limit is None or limit == -1:  # Unlimited
            return True
        return current_usage < limit

    def get_quota_info(self, organization_id: UUID) -> dict[str, Any]:
        """Get all quota information for an organization."""
        license_info = self.get_license(organization_id)
        plan_def = self.get_plan_definition(license_info.effective_plan)

        return {
            "plan": license_info.effective_plan.value,
            "limits": plan_def.limits,
            "current_usage": {
                "users": license_info.used_seats,
                "seats": license_info.seats,
            },
        }

    # --- Feature Flags ---

    def is_feature_enabled(self, organization_id: UUID, feature: str) -> bool:
        """Check if a feature flag is enabled for the organization's plan."""
        license_info = self.get_license(organization_id)
        plan_def = self.get_plan_definition(license_info.effective_plan)
        return plan_def.features.get(feature, False)

    # --- Future Billing Integration ---

    def prepare_billing_portal_session(self, organization_id: UUID) -> dict[str, Any]:
        """Prepare data for Stripe billing portal (future integration)."""
        license_info = self.get_license(organization_id)
        plan_def = self.get_plan_definition(license_info.plan)

        return {
            "customer_id": str(organization_id),  # Would map to Stripe customer
            "current_plan": license_info.plan.value,
            "billing_cycle": license_info.billing_cycle,
            "seats": license_info.seats,
            "stripe_price_id": plan_def.stripe_price_id,
            "subscription_ends_at": license_info.subscription_ends_at.isoformat() if license_info.subscription_ends_at else None,
        }

    def handle_billing_webhook(self, event_type: str, data: dict[str, Any]) -> LicenseInfo | None:
        """
        Handle billing webhook events (future Stripe integration).

        Event types:
        - subscription.created
        - subscription.updated
        - subscription.deleted
        - invoice.payment_succeeded
        - invoice.payment_failed
        - customer.subscription.trial_will_end
        """
        # TODO: Implement when billing integration is added
        # This is a placeholder for future implementation
        return None


# Global singleton
_license_manager: LicenseManager | None = None


def get_license_manager() -> LicenseManager:
    """Get the global license manager instance."""
    global _license_manager
    if _license_manager is None:
        _license_manager = LicenseManager()
    return _license_manager


def reset_license_manager() -> None:
    """Reset the global license manager (for testing)."""
    global _license_manager
    _license_manager = None