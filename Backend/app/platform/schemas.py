"""
Platform Layer Schemas - Pydantic v2 DTOs for API requests/responses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --- Plan Schemas ---


class PlanLimit(BaseModel):
    """Plan limit definition."""

    name: str
    value: int | str | None
    description: str | None = None


class PlanFeature(BaseModel):
    """Plan feature flag."""

    name: str
    enabled: bool
    description: str | None = None


class PlanSchema(BaseModel):
    """Plan definition for API responses."""

    model_config = ConfigDict(from_attributes=True)

    tier: str
    name: str
    description: str
    monthly_price_usd: float | None = None
    yearly_price_usd: float | None = None
    capabilities: list[str] = []
    limits: dict[str, Any] = {}
    features: dict[str, bool] = {}


class PlansResponse(BaseModel):
    """Response for GET /platform/plans."""

    plans: list[PlanSchema]


# --- Capability Schemas ---


class CapabilityMetadata(BaseModel):
    """Capability metadata for UI."""

    icon: str | None = None
    endpoint: str | None = None
    max_file_size_mb: int | None = None
    connectors: list[str] | None = None
    analysis_types: list[str] | None = None
    chart_types: list[str] | None = None
    supported: list[str] | None = None
    configuration_required: bool | None = None
    vector_stores: list[str] | None = None
    backend: str | None = None
    max_parallel_agents: int | None = None
    timeout_seconds: int | None = None
    memory_limit_mb: int | None = None
    max_steps: int | None = None
    retention_days: int | None = None
    custom_roles: bool | None = None
    frameworks: list[str] | None = None
    rate_limit: str | None = None
    schedules: list[str] | None = None
    channels: list[str] | None = None
    max_widgets: int | None = None
    sharing: bool | None = None


class CapabilitySchema(BaseModel):
    """Capability definition for API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    category: str
    minimum_plan: str
    enabled: bool
    dependencies: list[str] = []
    metadata: dict[str, Any] = {}


class CapabilityResolutionSchema(BaseModel):
    """Capability availability check result."""

    capability_id: str
    available: bool
    reason: str | None = None
    required_plan: str | None = None
    current_plan: str | None = None
    missing_dependencies: list[str] = []


class CapabilitiesResponse(BaseModel):
    """Response for GET /platform/capabilities."""

    capabilities: list[CapabilitySchema]
    categories: list[str]
    plans: list[str]


class CheckCapabilityResponse(BaseModel):
    """Response for capability check."""

    capability_id: str
    available: bool
    reason: str | None = None
    required_plan: str | None = None
    current_plan: str | None = None
    missing_dependencies: list[str] = []


class AvailableCapabilitiesResponse(BaseModel):
    """Response for GET /platform/capabilities/available."""

    capabilities: list[str]


# --- License Schemas ---


class LicenseInfoSchema(BaseModel):
    """Organization license information."""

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


class LicenseResponse(BaseModel):
    """Response for GET /platform/license."""

    license: LicenseInfoSchema


class LicenseUpdateRequest(BaseModel):
    """Request for PATCH /platform/license."""

    plan: str = Field(..., description="Target plan tier")
    billing_cycle: str = Field(default="monthly", description="monthly or yearly")
    seats: int | None = Field(default=None, description="Number of seats")


class LicenseUpdateResponse(BaseModel):
    """Response for PATCH /platform/license."""

    license: LicenseInfoSchema


# --- Settings Schemas ---


class AIProviderPreferences(BaseModel):
    """AI provider preferences."""

    preferred_providers: list[str] = []
    fallback_providers: list[str] = []
    model_preferences: dict[str, str] = {}  # provider -> model


class SecuritySettings(BaseModel):
    """Security settings."""

    require_mfa: bool = False
    session_timeout_minutes: int = 60
    password_min_length: int = 8
    password_require_special: bool = True
    allowed_ip_ranges: list[str] = []
    sso_enabled: bool = False
    sso_provider: str | None = None
    sso_config: dict[str, Any] = {}


class BrandingSettings(BaseModel):
    """Branding settings."""

    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str = "#3B82F6"
    secondary_color: str = "#1E40AF"
    company_name: str | None = None
    custom_css: str | None = None


class RetentionPolicy(BaseModel):
    """Data retention policy."""

    chat_messages_days: int = 90
    reports_days: int = 365
    files_days: int = 365
    audit_logs_days: int = 365
    analytics_days: int = 365


class OrganizationSettingsResponse(BaseModel):
    """Complete organization settings response."""

    organization_id: UUID
    plan: str
    enabled_capabilities: list[str] = []
    disabled_capabilities: list[str] = []

    # AI Preferences
    ai_provider_preferences: AIProviderPreferences = Field(default_factory=AIProviderPreferences)
    default_llm_provider: str | None = None
    default_llm_model: str | None = None
    memory_backend: str = "in_memory"

    # Connectors
    preferred_connectors: list[str] = []

    # Security
    security_settings: SecuritySettings = Field(default_factory=SecuritySettings)

    # Branding
    branding: BrandingSettings = Field(default_factory=BrandingSettings)

    # Localization
    timezone: str = "UTC"
    locale: str = "en-US"

    # Retention
    retention_policy: RetentionPolicy = Field(default_factory=RetentionPolicy)

    # Metadata
    updated_at: datetime | None = None


class OrganizationSettingsUpdate(BaseModel):
    """Request for updating organization settings."""

    enabled_capabilities: list[str] | None = None
    disabled_capabilities: list[str] | None = None

    ai_provider_preferences: AIProviderPreferences | None = None
    default_llm_provider: str | None = None
    default_llm_model: str | None = None
    memory_backend: str | None = None

    preferred_connectors: list[str] | None = None

    security_settings: SecuritySettings | None = None
    branding: BrandingSettings | None = None
    timezone: str | None = None
    locale: str | None = None
    retention_policy: RetentionPolicy | None = None


# --- Connector Schemas ---


class ConnectorMetadata(BaseModel):
    """Connector metadata."""

    id: str
    name: str
    description: str
    category: str  # warehouse, crm, analytics, etc.
    icon: str | None = None
    auth_type: str  # oauth, api_key, basic, certificate
    config_schema: dict[str, Any] = {}
    required_plan: str
    status: str = "available"  # available, beta, deprecated
    documentation_url: str | None = None


class AvailableConnectorsResponse(BaseModel):
    """Response for GET /platform/connectors."""

    connectors: list[ConnectorMetadata]


# --- Quota Schemas ---


class QuotaInfo(BaseModel):
    """Quota information."""

    plan: str
    limits: dict[str, Any]
    current_usage: dict[str, int] = {}


class QuotaResponse(BaseModel):
    """Response for GET /platform/quota."""

    quota: QuotaInfo


class QuotaCheckRequest(BaseModel):
    """Request for POST /platform/quota/check."""

    limit_name: str
    current_usage: int = 0


class QuotaCheckResponse(BaseModel):
    """Response for POST /platform/quota/check."""

    limit_name: str
    limit_value: int | str | None
    current_usage: int
    within_limit: bool
    remaining: int | None = None


# --- Error Schemas ---


class PlatformError(BaseModel):
    """Platform layer error."""

    code: str
    message: str
    details: dict[str, Any] | None = None