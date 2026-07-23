"""
Platform API Router.

Provides REST endpoints for:
- GET /platform/plans - List available plans
- GET /platform/capabilities - List all capabilities
- GET /platform/license - Get current organization license
- PATCH /platform/license - Upgrade/downgrade plan
- GET /platform/settings - Get organization settings
- PATCH /platform/settings - Update organization settings
"""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import DBSession, CurrentPrincipal
from app.platform.capabilities.registry import get_capability_registry
from app.platform.capabilities.models import PlanTier
from app.platform.licensing.manager import (
    get_license_manager,
    LicenseError,
    PlanNotFoundError,
    UpgradeNotAllowedError,
    DowngradeNotAllowedError,
)
from app.platform.organizations.service import OrganizationSettingsService
from app.platform.organizations.schemas import (
    OrganizationSettingsUpdate,
    OrganizationSettingsResponse,
    AvailableConnectorsResponse,
)

router = APIRouter(prefix="/platform", tags=["platform"])


# --- Helper dependencies ---

def get_org_service(session: DBSession) -> OrganizationSettingsService:
    """Get organization settings service."""
    return OrganizationSettingsService(session)


def get_capability_registry_dep():
    """Get capability registry."""
    return get_capability_registry()


def get_license_manager_dep():
    """Get license manager."""
    return get_license_manager()


# --- Plan Endpoints ---

@router.get("/plans")
async def list_plans(
    principal: CurrentPrincipal,
    license_manager: Annotated[Any, Depends(get_license_manager_dep)],
):
    """
    List all available subscription plans.

    Returns plan definitions with capabilities, limits, and pricing.
    """
    plans = license_manager.list_plans()
    return {
        "plans": [p.to_dict() for p in plans],
        "current_plan": principal.role,  # placeholder - could add org plan to principal
    }


@router.get("/capabilities")
async def list_capabilities(
    principal: CurrentPrincipal,
    registry: Annotated[Any, Depends(get_capability_registry_dep)],
    category: str | None = None,
    plan: str | None = None,
):
    """
    List all platform capabilities.

    Query params:
    - category: Filter by capability category
    - plan: Filter by minimum plan tier
    """
    caps = registry.list_all()

    if category:
        try:
            from app.platform.capabilities.models import CapabilityCategory
            cat = CapabilityCategory(category)
            caps = [c for c in caps if c.category == cat]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category: {category}",
            )

    if plan:
        try:
            plan_tier = PlanTier(plan)
            caps = [c for c in caps if c.minimum_plan == plan_tier or c.minimum_plan.hierarchy_rank() <= plan_tier.hierarchy_rank()]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid plan: {plan}",
            )

    return {
        "capabilities": [c.to_dict() for c in caps],
        "categories": [c.value for c in CapabilityCategory],
        "plans": [p.value for p in PlanTier],
    }


# --- License Endpoints ---

@router.get("/license")
async def get_license(
    principal: CurrentPrincipal,
    license_manager: Annotated[Any, Depends(get_license_manager_dep)],
):
    """
    Get current organization license information.

    Returns plan, status, trial/subscription dates, seats, and limits.
    """
    org_id = UUID(principal.organization_id)
    license_info = license_manager.get_license(org_id)
    return license_info.to_dict()


@router.patch("/license")
async def update_license(
    request: dict,  # { "plan": "professional", "billing_cycle": "monthly", "seats": 10 }
    principal: CurrentPrincipal,
    license_manager: Annotated[Any, Depends(get_license_manager_dep)],
):
    """
    Upgrade or downgrade organization plan.

    Body:
    - plan: Target plan tier (starter, professional, enterprise)
    - billing_cycle: "monthly" or "yearly"
    - seats: Number of seats (optional)
    """
    org_id = UUID(principal.organization_id)

    plan_str = request.get("plan")
    if not plan_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="plan is required",
        )

    try:
        target_plan = PlanTier(plan_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid plan: {plan_str}",
        )

    billing_cycle = request.get("billing_cycle", "monthly")
    seats = request.get("seats")

    try:
        current_license = license_manager.get_license(org_id)
        current_plan = current_license.plan

        if target_plan.hierarchy_rank() > current_plan.hierarchy_rank():
            # Upgrade
            updated = license_manager.upgrade_plan(
                org_id, target_plan, billing_cycle, seats
            )
        elif target_plan.hierarchy_rank() < current_plan.hierarchy_rank():
            # Downgrade
            updated = license_manager.downgrade_plan(org_id, target_plan, billing_cycle)
        else:
            # Same plan - just update billing cycle/seats
            updated = current_license

        return updated.to_dict()

    except PlanNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except UpgradeNotAllowedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except DowngradeNotAllowedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except LicenseError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# --- Settings Endpoints ---

@router.get("/settings", response_model=OrganizationSettingsResponse)
async def get_settings(
    principal: CurrentPrincipal,
    org_service: OrganizationSettingsService = Depends(get_org_service),
):
    """
    Get complete organization platform settings.

    Includes capabilities, AI preferences, connectors, security, branding, etc.
    """
    org_id = UUID(principal.organization_id)
    try:
        return await org_service.get_settings(org_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.patch("/settings", response_model=OrganizationSettingsResponse)
async def update_settings(
    update: OrganizationSettingsUpdate,
    principal: CurrentPrincipal,
    org_service: OrganizationSettingsService = Depends(get_org_service),
):
    """
    Update organization platform settings.

    Allows updating:
    - enabled_capabilities / disabled_capabilities
    - AI provider preferences
    - Default LLM provider/model
    - Memory backend
    - Preferred connectors
    - Security settings
    - Branding
    - Timezone / locale
    - Retention policy
    """
    org_id = UUID(principal.organization_id)
    try:
        return await org_service.update_settings(org_id, update)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# --- Additional Utility Endpoints ---

@router.get("/capabilities/check/{capability_id}")
async def check_capability(
    capability_id: str,
    principal: CurrentPrincipal,
    org_service: OrganizationSettingsService = Depends(get_org_service),
):
    """Check if a specific capability is available for the organization."""
    org_id = UUID(principal.organization_id)
    result = await org_service.check_capability(org_id, capability_id)
    return result


@router.get("/capabilities/available")
async def list_available_capabilities(
    principal: CurrentPrincipal,
    org_service: OrganizationSettingsService = Depends(get_org_service),
):
    """List all capabilities available to the current organization."""
    org_id = UUID(principal.organization_id)
    caps = await org_service.get_available_capabilities(org_id)
    return {"capabilities": caps}


@router.get("/connectors", response_model=AvailableConnectorsResponse)
async def list_connectors(
    principal: CurrentPrincipal,
    org_service: OrganizationSettingsService = Depends(get_org_service),
):
    """List available data connectors for the organization's plan."""
    org_id = UUID(principal.organization_id)
    return await org_service.get_connectors(org_id)


@router.get("/quota")
async def get_quota(
    principal: CurrentPrincipal,
    license_manager: Annotated[Any, Depends(get_license_manager_dep)],
):
    """Get quota/limits information for the organization."""
    org_id = UUID(principal.organization_id)
    return license_manager.get_quota_info(org_id)


@router.post("/quota/check")
async def check_quota(
    request: dict,  # { "limit_name": "max_queries_per_month", "current_usage": 100 }
    principal: CurrentPrincipal,
    license_manager: Annotated[Any, Depends(get_license_manager_dep)],
):
    """Check if current usage is within limits."""
    org_id = UUID(principal.organization_id)
    limit_name = request.get("limit_name")
    current_usage = request.get("current_usage", 0)

    if not limit_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit_name is required",
        )

    within_limit = license_manager.check_limit(org_id, limit_name, current_usage)
    limit_value = license_manager.get_limit(org_id, limit_name)

    return {
        "limit_name": limit_name,
        "limit_value": limit_value,
        "current_usage": current_usage,
        "within_limit": within_limit,
        "remaining": (limit_value - current_usage) if limit_value and limit_value != -1 else None,
    }