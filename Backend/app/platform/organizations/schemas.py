"""
Platform Organizations - Schemas and services for organization settings management.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --- Plan & License Schemas ---


class PlanInfo(BaseModel):
    """Plan information for API responses."""

    tier: str
    name: str
    description: str
    monthly_price_usd: float | None = None
    yearly_price_usd: float | None = None
    capabilities: list[str]
    limits: dict[str, Any]
    features: dict[str, Any]


class LicenseInfo(BaseModel):
    """License information for an organization."""

    organization_id: UUID
    plan: str
    status: str
    trial_ends_at: datetime | None = None
    subscription_ends_at: datetime | None = None
    grace_period_ends_at: datetime | None = None
    billing_cycle: str
    seats: int
    used_seats: int
    is_active: bool
    is_trial: bool
    is_expired: bool
    days_remaining: int | None = None
    effective_plan: str
    metadata: dict[str, Any] = {}


class OrganizationSettings(BaseModel):
    """Complete organization settings for platform configuration."""

    model_config = ConfigDict(from_attributes=True)

    # Basic
    id: UUID
    name: str
    slug: str
    plan: str

    # Capabilities
    enabled_capabilities: list[str] = []
    disabled_capabilities: list[str] = []

    # AI Preferences
    ai_provider_preferences: dict[str, Any] = {}
    default_llm_provider: str | None = None
    default_llm_model: str | None = None

    # Memory
    memory_backend: str = "in_memory"

    # Connectors
    preferred_connectors: list[str] = []

    # Security
    security_settings: dict[str, Any] = {}

    # Branding
    branding: dict[str, Any] = {}

    # Localization
    timezone: str = "UTC"
    locale: str = "en-US"

    # Retention
    retention_policy: dict[str, Any] = {}

    # License
    license_status: str = "trial"
    trial_ends_at: datetime | None = None
    subscription_ends_at: datetime | None = None
    billing_cycle: str = "monthly"
    seats: int = 1


class OrganizationSettingsResponse(OrganizationSettings):
    """Response model for organization settings API."""
    pass


class OrganizationSettingsUpdate(BaseModel):
    """Updateable organization settings."""

    enabled_capabilities: list[str] | None = None
    disabled_capabilities: list[str] | None = None
    ai_provider_preferences: dict[str, Any] | None = None
    default_llm_provider: str | None = None
    default_llm_model: str | None = None
    memory_backend: str | None = None
    preferred_connectors: list[str] | None = None
    security_settings: dict[str, Any] | None = None
    branding: dict[str, Any] | None = None
    timezone: str | None = None
    locale: str | None = None
    retention_policy: dict[str, Any] | None = None


# --- Capability Schemas ---


class CapabilityInfo(BaseModel):
    """Capability information for API responses."""

    id: str
    name: str
    description: str
    category: str
    minimum_plan: str
    enabled: bool
    dependencies: list[str] = []
    metadata: dict[str, Any] = {}


class CapabilityCheckRequest(BaseModel):
    """Request to check capability availability."""

    capabilities: list[str]
    enabled_capabilities: list[str] | None = None


class CapabilityCheckResponse(BaseModel):
    """Response for capability check."""

    capability_id: str
    available: bool
    reason: str | None = None
    required_plan: str | None = None
    current_plan: str | None = None
    missing_dependencies: list[str] = []


class CapabilityBatchCheckResponse(BaseModel):
    """Batch capability check response."""

    results: dict[str, CapabilityCheckResponse]


# --- Plan Management Schemas ---


class PlanUpgradeRequest(BaseModel):
    """Request to upgrade plan."""

    plan: str = Field(..., pattern="^(starter|professional|enterprise)$")
    billing_cycle: str = Field(default="monthly", pattern="^(monthly|yearly)$")
    seats: int | None = Field(default=None, ge=1)


class PlanDowngradeRequest(BaseModel):
    """Request to downgrade plan."""

    plan: str = Field(..., pattern="^(starter|professional)$")
    billing_cycle: str = Field(default="monthly", pattern="^(monthly|yearly)$")


class PlanChangeResponse(BaseModel):
    """Response for plan change operations."""

    organization_id: UUID
    plan: str
    status: str
    billing_cycle: str
    seats: int
    effective_at: datetime
    message: str


# --- Connector Metadata ---


class ConnectorMetadata(BaseModel):
    """Metadata for a data connector."""

    id: str
    name: str
    description: str
    category: str
    minimum_plan: str
    auth_type: str  # oauth, api_key, username_password, certificate
    config_schema: dict[str, Any]  # JSON schema for configuration
    capabilities: list[str] = []  # What this connector enables
    status: str = "available"  # available, coming_soon, deprecated
    icon: str | None = None
    documentation_url: str | None = None


class AvailableConnectorsResponse(BaseModel):
    """Response listing available connectors."""

    connectors: list[ConnectorMetadata]