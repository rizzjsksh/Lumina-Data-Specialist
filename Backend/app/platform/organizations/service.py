"""
Organization Settings Service.

Manages platform-specific organization settings, capabilities, and preferences.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Organization
from app.platform.capabilities.models import PlanTier
from app.platform.capabilities.registry import get_capability_registry
from app.platform.licensing.manager import get_license_manager, LicenseStatus
from app.platform.organizations.schemas import (
    OrganizationSettingsUpdate,
    OrganizationSettingsResponse,
    AvailableConnectorsResponse,
    ConnectorMetadata,
)


# Connector metadata - PREPARATION ONLY, no implementations
CONNECTOR_METADATA = [
    ConnectorMetadata(
        id="salesforce",
        name="Salesforce",
        description="CRM data synchronization and analytics",
        category="crm",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="salesforce",
        documentation_url="https://docs.lumina.ai/connectors/salesforce",
    ),
    ConnectorMetadata(
        id="snowflake",
        name="Snowflake",
        description="Cloud data warehouse connector",
        category="warehouse",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="username_password",
        config_schema={"type": "object", "properties": {}},
        status="available",
        icon="snowflake",
        documentation_url="https://docs.lumina.ai/connectors/snowflake",
    ),
    ConnectorMetadata(
        id="sap",
        name="SAP",
        description="ERP system integration",
        category="erp",
        minimum_plan=PlanTier.ENTERPRISE,
        auth_type="api_key",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="sap",
        documentation_url="https://docs.lumina.ai/connectors/sap",
    ),
    ConnectorMetadata(
        id="oracle",
        name="Oracle Database",
        description="Oracle database connector",
        category="warehouse",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="username_password",
        config_schema={"type": "object", "properties": {}},
        status="available",
        icon="oracle",
        documentation_url="https://docs.lumina.ai/connectors/oracle",
    ),
    ConnectorMetadata(
        id="hubspot",
        name="HubSpot",
        description="Marketing and CRM platform",
        category="crm",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="hubspot",
        documentation_url="https://docs.lumina.ai/connectors/hubspot",
    ),
    ConnectorMetadata(
        id="workday",
        name="Workday",
        description="HR and finance platform",
        category="erp",
        minimum_plan=PlanTier.ENTERPRISE,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="workday",
        documentation_url="https://docs.lumina.ai/connectors/workday",
    ),
    ConnectorMetadata(
        id="google_analytics",
        name="Google Analytics",
        description="Web analytics data",
        category="analytics",
        minimum_plan=PlanTier.STARTER,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="google-analytics",
        documentation_url="https://docs.lumina.ai/connectors/google-analytics",
    ),
    ConnectorMetadata(
        id="microsoft_dynamics",
        name="Microsoft Dynamics 365",
        description="ERP and CRM platform",
        category="erp",
        minimum_plan=PlanTier.ENTERPRISE,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="microsoft-dynamics",
        documentation_url="https://docs.lumina.ai/connectors/dynamics",
    ),
    ConnectorMetadata(
        id="powerbi",
        name="Power BI",
        description="Business intelligence platform",
        category="bi",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="powerbi",
        documentation_url="https://docs.lumina.ai/connectors/powerbi",
    ),
    ConnectorMetadata(
        id="tableau",
        name="Tableau",
        description="Data visualization platform",
        category="bi",
        minimum_plan=PlanTier.PROFESSIONAL,
        auth_type="oauth",
        config_schema={"type": "object", "properties": {}},
        status="coming_soon",
        icon="tableau",
        documentation_url="https://docs.lumina.ai/connectors/tableau",
    ),
]


class OrganizationSettingsService:
    """Service for managing organization platform settings."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.capability_registry = get_capability_registry()
        self.license_manager = get_license_manager()

    async def get_organization(self, organization_id: UUID) -> Organization | None:
        """Get organization by ID."""
        result = await self.session.execute(
            select(Organization).where(Organization.id == organization_id)
        )
        return result.scalar_one_or_none()

    async def get_settings(self, organization_id: UUID) -> OrganizationSettingsResponse:
        """Get complete platform settings for an organization."""
        org = await self.get_organization(organization_id)
        if not org:
            raise ValueError(f"Organization {organization_id} not found")

        license_info = self.license_manager.get_license(organization_id)
        plan_tier = PlanTier(license_info.effective_plan.value)

        # Get available capabilities
        available_caps = self.license_manager.get_available_capabilities(
            organization_id,
            enabled_capabilities=set(org.enabled_capabilities),
        )

        # Build capability details
        capability_details = []
        for cap_id in available_caps:
            cap = self.capability_registry.get(cap_id)
            if cap:
                capability_details.append(cap.to_dict())

        return OrganizationSettingsResponse(
            organization_id=str(organization_id),
            name=org.name,
            slug=org.slug,
            plan=license_info.plan.value,
            license_status=license_info.status.value,
            trial_ends_at=license_info.trial_ends_at,
            subscription_ends_at=license_info.subscription_ends_at,
            billing_cycle=license_info.billing_cycle,
            seats=license_info.seats,
            used_seats=license_info.used_seats,
            enabled_capabilities=org.enabled_capabilities,
            disabled_capabilities=org.disabled_capabilities,
            available_capabilities=capability_details,
            ai_provider_preferences=org.ai_provider_preferences,
            default_llm_provider=org.default_llm_provider,
            default_llm_model=org.default_llm_model,
            memory_backend=org.memory_backend,
            preferred_connectors=org.preferred_connectors,
            security_settings=org.security_settings,
            branding=org.branding,
            timezone=org.timezone,
            locale=org.locale,
            retention_policy=org.retention_policy,
        )

    async def update_settings(
        self, organization_id: UUID, update: OrganizationSettingsUpdate
    ) -> OrganizationSettingsResponse:
        """Update organization platform settings."""
        org = await self.get_organization(organization_id)
        if not org:
            raise ValueError(f"Organization {organization_id} not found")

        # Validate capability changes
        if update.enabled_capabilities is not None:
            for cap_id in update.enabled_capabilities:
                cap = self.capability_registry.get(cap_id)
                if not cap:
                    raise ValueError(f"Unknown capability: {cap_id}")

        if update.disabled_capabilities is not None:
            for cap_id in update.disabled_capabilities:
                cap = self.capability_registry.get(cap_id)
                if not cap:
                    raise ValueError(f"Unknown capability: {cap_id}")

        # Check for conflicts
        if update.enabled_capabilities and update.disabled_capabilities:
            conflict = set(update.enabled_capabilities) & set(update.disabled_capabilities)
            if conflict:
                raise ValueError(f"Capabilities cannot be both enabled and disabled: {conflict}")

        # Apply updates
        update_data = update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(org, field, value)

        org.updated_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(org)

        # Invalidate license cache
        self.license_manager.invalidate_cache(organization_id)

        return await self.get_settings(organization_id)

    async def get_available_capabilities(
        self, organization_id: UUID
    ) -> list[dict[str, Any]]:
        """Get all capabilities available to the organization."""
        license_info = self.license_manager.get_license(organization_id)
        plan_tier = PlanTier(license_info.effective_plan.value)

        org = await self.get_organization(organization_id)
        enabled = set(org.enabled_capabilities) if org else set()

        available = self.license_manager.get_available_capabilities(
            organization_id, enabled_capabilities=enabled
        )

        result = []
        for cap_id in available:
            cap = self.capability_registry.get(cap_id)
            if cap:
                result.append(cap.to_dict())

        return result

    async def check_capability(
        self, organization_id: UUID, capability_id: str
    ) -> dict[str, Any]:
        """Check if a specific capability is available."""
        org = await self.get_organization(organization_id)
        enabled = set(org.enabled_capabilities) if org else set()

        resolution = self.license_manager.check_capability(
            organization_id, capability_id, enabled_capabilities=enabled
        )

        return resolution.to_dict()

    async def get_connectors(
        self, organization_id: UUID
    ) -> AvailableConnectorsResponse:
        """Get available connectors for the organization's plan."""
        license_info = self.license_manager.get_license(organization_id)
        plan_tier = PlanTier(license_info.effective_plan.value)

        available = []
        for conn in CONNECTOR_METADATA:
            # Filter by plan
            if not plan_tier.includes(conn.minimum_plan):
                continue
            available.append(conn)

        return AvailableConnectorsResponse(connectors=available)

    async def get_quota_info(self, organization_id: UUID) -> dict[str, Any]:
        """Get quota information for the organization."""
        return self.license_manager.get_quota_info(organization_id)

    async def check_limit(
        self, organization_id: UUID, limit_name: str, current_usage: int
    ) -> bool:
        """Check if current usage is within limits."""
        return self.license_manager.check_limit(organization_id, limit_name, current_usage)