"""
Platform & Licensing Layer - Main package.

Provides capability registry, license management, and organization settings.
"""

from .capabilities import (
    Capability,
    CapabilityCategory,
    CapabilityRegistry,
    PlanTier,
    get_capability_registry,
)
from .licensing import (
    LicenseError,
    LicenseInfo,
    LicenseManager,
    LicenseStatus,
    PlanDefinition,
    PlanNotFoundError,
    UpgradeNotAllowedError,
    DowngradeNotAllowedError,
    get_license_manager,
    PLAN_DEFINITIONS,
)
from .organizations import (
    OrganizationSettingsService,
)
from .api import router as platform_router
from .schemas import (
    PlanSchema,
    PlansResponse,
    CapabilitySchema,
    CapabilitiesResponse,
    CapabilityResolutionSchema,
    CheckCapabilityResponse,
    AvailableCapabilitiesResponse,
    LicenseInfoSchema,
    LicenseResponse,
    LicenseUpdateRequest,
    LicenseUpdateResponse,
    OrganizationSettingsResponse,
    OrganizationSettingsUpdate,
    AIProviderPreferences,
    SecuritySettings,
    BrandingSettings,
    RetentionPolicy,
    ConnectorMetadata,
    AvailableConnectorsResponse,
    QuotaInfo,
    QuotaResponse,
    QuotaCheckRequest,
    QuotaCheckResponse,
    PlatformError,
)

__all__ = [
    # Capabilities
    "Capability",
    "CapabilityCategory",
    "CapabilityRegistry",
    "PlanTier",
    "get_capability_registry",
    # Licensing
    "LicenseError",
    "LicenseInfo",
    "LicenseManager",
    "LicenseStatus",
    "PlanDefinition",
    "PlanNotFoundError",
    "UpgradeNotAllowedError",
    "DowngradeNotAllowedError",
    "get_license_manager",
    "PLAN_DEFINITIONS",
    # Organizations
    "OrganizationSettingsService",
    # API Router
    "platform_router",
    # Schemas
    "PlanSchema",
    "PlansResponse",
    "CapabilitySchema",
    "CapabilitiesResponse",
    "CapabilityResolutionSchema",
    "CheckCapabilityResponse",
    "AvailableCapabilitiesResponse",
    "LicenseInfoSchema",
    "LicenseResponse",
    "LicenseUpdateRequest",
    "LicenseUpdateResponse",
    "OrganizationSettingsResponse",
    "OrganizationSettingsUpdate",
    "AIProviderPreferences",
    "SecuritySettings",
    "BrandingSettings",
    "RetentionPolicy",
    "ConnectorMetadata",
    "AvailableConnectorsResponse",
    "QuotaInfo",
    "QuotaResponse",
    "QuotaCheckRequest",
    "QuotaCheckResponse",
    "PlatformError",
]