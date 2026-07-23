"""
Licensing data models.

Defines plan tiers, license status, license info, and plan definitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID


class PlanTier(str, Enum):
    """Subscription plan tiers in hierarchy order."""

    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    TRIAL = "trial"

    def hierarchy_rank(self) -> int:
        """Return numeric rank for plan comparison."""
        ranks = {
            PlanTier.TRIAL: 0,
            PlanTier.STARTER: 1,
            PlanTier.PROFESSIONAL: 2,
            PlanTier.ENTERPRISE: 3,
        }
        return ranks.get(self, 0)

    def includes(self, other: PlanTier) -> bool:
        """Check if this plan includes capabilities of another plan."""
        return self.hierarchy_rank() >= other.hierarchy_rank()


class LicenseStatus(str, Enum):
    """License status states."""

    ACTIVE = "active"
    TRIAL = "trial"
    EXPIRED = "expired"
    GRACE_PERIOD = "grace_period"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class PlanDefinition:
    """
    Complete plan definition including capabilities, limits, and features.

    This is the single source of truth for what each plan provides.
    """

    tier: PlanTier
    name: str
    description: str
    monthly_price_usd: int  # In cents
    yearly_price_usd: int   # In cents
    capabilities: tuple[str, ...]  # Capability IDs included
    limits: dict[str, Any]  # Quota limits (e.g., max_users, max_data_sources)
    features: dict[str, bool]  # Feature flags
    stripe_price_id: str | None = None  # Stripe price ID for billing integration
    stripe_yearly_price_id: str | None = None
    is_popular: bool = False
    sort_order: int = 0

    def get_capabilities(self) -> set[str]:
        return set(self.capabilities)

    def get_limit(self, limit_name: str, default: Any = None) -> Any:
        return self.limits.get(limit_name, default)

    def has_feature(self, feature_name: str) -> bool:
        return self.features.get(feature_name, False)


# Plan capability mappings - configuration driven
PLAN_CAPABILITIES: dict[PlanTier, tuple[str, ...]] = {
    PlanTier.STARTER: (
        "chat", "dashboard", "reports",
        "csv_upload", "excel_upload",
        "sql_engine", "visualization_engine",
    ),
    PlanTier.PROFESSIONAL: (
        "chat", "dashboard", "reports",
        "csv_upload", "excel_upload", "pdf_upload",
        "sql_engine", "python_engine", "research_engine", "visualization_engine",
        "warehouse_connectors",
        "rag", "advanced_reasoning",
        "api_access", "scheduled_reports", "notifications",
        "custom_dashboards",
    ),
    PlanTier.ENTERPRISE: (
        "chat", "dashboard", "reports",
        "csv_upload", "excel_upload", "pdf_upload",
        "sql_engine", "python_engine", "research_engine", "visualization_engine",
        "warehouse_connectors",
        "rag", "graph_memory", "autonomous_agents", "sandbox_execution", "advanced_reasoning",
        "audit_logs", "rbac", "compliance",
        "api_access", "scheduled_reports", "notifications",
        "custom_dashboards",
    ),
    PlanTier.TRIAL: (
        "chat", "dashboard", "reports",
        "csv_upload", "excel_upload",
        "sql_engine", "python_engine", "visualization_engine",
    ),
}

# Plan limit definitions
PLAN_LIMITS: dict[PlanTier, dict[str, Any]] = {
    PlanTier.STARTER: {
        "max_users": 5,
        "max_data_sources": 3,
        "max_reports_per_month": 50,
        "max_dashboards": 10,
        "max_file_size_mb": 100,
        "max_query_rows": 10000,
        "api_rate_limit_per_min": 100,
        "retention_days": 90,
        "max_scheduled_reports": 0,
        "max_team_members": 5,
    },
    PlanTier.PROFESSIONAL: {
        "max_users": 25,
        "max_data_sources": 10,
        "max_reports_per_month": 500,
        "max_dashboards": 50,
        "max_file_size_mb": 500,
        "max_query_rows": 100000,
        "api_rate_limit_per_min": 1000,
        "retention_days": 365,
        "max_scheduled_reports": 20,
        "max_team_members": 25,
    },
    PlanTier.ENTERPRISE: {
        "max_users": -1,  # Unlimited
        "max_data_sources": -1,
        "max_reports_per_month": -1,
        "max_dashboards": -1,
        "max_file_size_mb": 2000,
        "max_query_rows": -1,
        "api_rate_limit_per_min": 10000,
        "retention_days": -1,  # Unlimited
        "max_scheduled_reports": -1,
        "max_team_members": -1,
    },
    PlanTier.TRIAL: {
        "max_users": 5,
        "max_data_sources": 2,
        "max_reports_per_month": 20,
        "max_dashboards": 5,
        "max_file_size_mb": 100,
        "max_query_rows": 5000,
        "api_rate_limit_per_min": 50,
        "retention_days": 14,
        "max_scheduled_reports": 0,
        "max_team_members": 5,
    },
}

# Plan feature flags
PLAN_FEATURES: dict[PlanTier, dict[str, bool]] = {
    PlanTier.STARTER: {
        "custom_branding": False,
        "sso": False,
        "audit_logs": False,
        "custom_roles": False,
        "dedicated_support": False,
        "sla": False,
        "data_export": True,
        "white_label": False,
    },
    PlanTier.PROFESSIONAL: {
        "custom_branding": True,
        "sso": False,
        "audit_logs": False,
        "custom_roles": False,
        "dedicated_support": False,
        "sla": False,
        "data_export": True,
        "white_label": False,
    },
    PlanTier.ENTERPRISE: {
        "custom_branding": True,
        "sso": True,
        "audit_logs": True,
        "custom_roles": True,
        "dedicated_support": True,
        "sla": True,
        "data_export": True,
        "white_label": True,
    },
    PlanTier.TRIAL: {
        "custom_branding": False,
        "sso": False,
        "audit_logs": False,
        "custom_roles": False,
        "dedicated_support": False,
        "sla": False,
        "data_export": False,
        "white_label": False,
    },
}

# Complete plan definitions
PLAN_DEFINITIONS: dict[PlanTier, PlanDefinition] = {
    PlanTier.STARTER: PlanDefinition(
        tier=PlanTier.STARTER,
        name="Starter",
        description="For small teams getting started with AI analytics",
        monthly_price_usd=4900,  # $49.00
        yearly_price_usd=49000,  # $490.00 (17% off)
        capabilities=PLAN_CAPABILITIES[PlanTier.STARTER],
        limits=PLAN_LIMITS[PlanTier.STARTER],
        features=PLAN_FEATURES[PlanTier.STARTER],
        sort_order=1,
    ),
    PlanTier.PROFESSIONAL: PlanDefinition(
        tier=PlanTier.PROFESSIONAL,
        name="Professional",
        description="For growing teams that need deeper analysis",
        monthly_price_usd=19900,  # $199.00
        yearly_price_usd=199000,  # $1,990.00 (17% off)
        capabilities=PLAN_CAPABILITIES[PlanTier.PROFESSIONAL],
        limits=PLAN_LIMITS[PlanTier.PROFESSIONAL],
        features=PLAN_FEATURES[PlanTier.PROFESSIONAL],
        is_popular=True,
        sort_order=2,
    ),
    PlanTier.ENTERPRISE: PlanDefinition(
        tier=PlanTier.ENTERPRISE,
        name="Enterprise",
        description="For organizations with advanced security needs",
        monthly_price_usd=0,  # Custom pricing
        yearly_price_usd=0,
        capabilities=PLAN_CAPABILITIES[PlanTier.ENTERPRISE],
        limits=PLAN_LIMITS[PlanTier.ENTERPRISE],
        features=PLAN_FEATURES[PlanTier.ENTERPRISE],
        sort_order=3,
    ),
    PlanTier.TRIAL: PlanDefinition(
        tier=PlanTier.TRIAL,
        name="Free Trial",
        description="14-day full-featured trial",
        monthly_price_usd=0,
        yearly_price_usd=0,
        capabilities=PLAN_CAPABILITIES[PlanTier.TRIAL],
        limits=PLAN_LIMITS[PlanTier.TRIAL],
        features=PLAN_FEATURES[PlanTier.TRIAL],
        sort_order=0,
    ),
}


@dataclass(frozen=True, slots=True)
class LicenseInfo:
    """
    Organization license information.

    Aggregates plan, status, limits, and metadata.
    """

    organization_id: UUID
    plan: PlanTier
    status: LicenseStatus
    subscription_ends_at: datetime | None = None
    trial_ends_at: datetime | None = None
    grace_period_ends_at: datetime | None = None
    billing_cycle: str = "monthly"  # "monthly" | "yearly"
    seats: int = 1
    used_seats: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def effective_plan(self) -> PlanTier:
        """Get the effective plan based on status."""
        if self.status in (LicenseStatus.EXPIRED, LicenseStatus.SUSPENDED, LicenseStatus.CANCELLED):
            return PlanTier.STARTER  # Fallback to minimal
        return self.plan

    @property
    def is_active(self) -> bool:
        """Check if license is active (not expired/suspended)."""
        return self.status in (LicenseStatus.ACTIVE, LicenseStatus.TRIAL)

    @property
    def is_trial(self) -> bool:
        return self.status == LicenseStatus.TRIAL

    @property
    def is_expired(self) -> bool:
        """Check if license/trial has expired."""
        now = datetime.now(timezone.utc)

        if self.trial_ends_at and now > self.trial_ends_at:
            return True
        if self.subscription_ends_at and now > self.subscription_ends_at:
            return True
        if self.grace_period_ends_at and now > self.grace_period_ends_at:
            return True
        return False

    @property
    def days_until_expiration(self) -> int | None:
        """Days until trial/subscription expires."""
        now = datetime.now(timezone.utc)

        if self.trial_ends_at:
            delta = self.trial_ends_at - now
            return max(0, delta.days)
        if self.subscription_ends_at:
            delta = self.subscription_ends_at - now
            return max(0, delta.days)
        if self.grace_period_ends_at:
            delta = self.grace_period_ends_at - now
            return max(0, delta.days)
        return None

    def to_dict(self) -> dict[str, Any]:
        """Serialize for API responses."""
        return {
            "organization_id": str(self.organization_id),
            "plan": self.plan.value,
            "effective_plan": self.effective_plan.value,
            "status": self.status.value,
            "is_active": self.is_active,
            "is_trial": self.is_trial,
            "is_expired": self.is_expired,
            "days_until_expiration": self.days_until_expiration,
            "subscription_ends_at": self.subscription_ends_at.isoformat() if self.subscription_ends_at else None,
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "grace_period_ends_at": self.grace_period_ends_at.isoformat() if self.grace_period_ends_at else None,
            "billing_cycle": self.billing_cycle,
            "seats": self.seats,
            "used_seats": self.used_seats,
            "metadata": self.metadata,
        }


# --- Exceptions ---

class LicenseError(Exception):
    """Base license error."""

    def __init__(self, message: str, code: str = "license_error"):
        super().__init__(message)
        self.code = code


class PlanNotFoundError(LicenseError):
    def __init__(self, plan: PlanTier):
        super().__init__(f"Plan '{plan.value}' not found", "plan_not_found")
        self.plan = plan


class UpgradeNotAllowedError(LicenseError):
    def __init__(self, from_plan: PlanTier, to_plan: PlanTier):
        super().__init__(
            f"Cannot upgrade from {from_plan.value} to {to_plan.value}",
            "upgrade_not_allowed",
        )
        self.from_plan = from_plan
        self.to_plan = to_plan


class DowngradeNotAllowedError(LicenseError):
    def __init__(self, message: str):
        super().__init__(message, "downgrade_not_allowed")


class CapabilityNotAvailableError(LicenseError):
    def __init__(self, capability_id: str, reason: str, required_plan: PlanTier | None = None):
        msg = f"Capability '{capability_id}' not available: {reason}"
        super().__init__(msg, "capability_not_available")
        self.capability_id = capability_id
        self.reason = reason
        self.required_plan = required_plan


class LimitExceededError(LicenseError):
    def __init__(self, limit_name: str, current: int, limit: int):
        super().__init__(f"Limit '{limit_name}' exceeded: {current}/{limit}", "limit_exceeded")
        self.limit_name = limit_name
        self.current = current
        self.limit = limit