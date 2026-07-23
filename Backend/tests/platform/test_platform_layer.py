"""
Tests for the Platform & Licensing Layer.

Covers:
- Capability resolution
- Plan lookup
- License validation
- Organization isolation
- Feature gating
- Supervisor integration
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.platform.capabilities.models import (
    Capability,
    CapabilityCategory,
    PlanTier,
)
from app.platform.capabilities.registry import CapabilityRegistry, get_capability_registry
from app.platform.capabilities.supervisor_integration import (
    CapabilityGateResult,
    SupervisorCapabilityGate,
    get_supervisor_capability_gate,
)
from app.platform.licensing.manager import (
    LicenseInfo,
    LicenseManager,
    LicenseStatus,
    PlanDefinition,
    get_license_manager,
    PLAN_DEFINITIONS,
)
from app.platform.organizations.schemas import (
    ConnectorMetadata,
    OrganizationSettingsUpdate,
)
from app.platform.supervisor_integration import (
    AGENT_MINIMUM_PLAN,
    AGENT_REQUIRED_CAPABILITIES,
    CapabilityCheckResult,
    check_task_capabilities,
    dispatch_with_capability_check,
)


class TestPlanTier:
    """Tests for PlanTier enum."""

    def test_hierarchy_rank(self):
        assert PlanTier.STARTER.hierarchy_rank() == 1
        assert PlanTier.PROFESSIONAL.hierarchy_rank() == 2
        assert PlanTier.ENTERPRISE.hierarchy_rank() == 3

    def test_includes(self):
        assert PlanTier.ENTERPRISE.includes(PlanTier.PROFESSIONAL)
        assert PlanTier.ENTERPRISE.includes(PlanTier.STARTER)
        assert PlanTier.PROFESSIONAL.includes(PlanTier.STARTER)
        assert not PlanTier.STARTER.includes(PlanTier.PROFESSIONAL)
        assert not PlanTier.PROFESSIONAL.includes(PlanTier.ENTERPRISE)

    def test_trial_rank(self):
        assert PlanTier.TRIAL.hierarchy_rank() == 0


class TestCapability:
    """Tests for Capability model."""

    def test_capability_creation(self):
        cap = Capability(
            id="test_cap",
            name="Test Capability",
            description="A test capability",
            category=CapabilityCategory.ANALYTICS,
            minimum_plan=PlanTier.PROFESSIONAL,
        )
        assert cap.id == "test_cap"
        assert cap.minimum_plan == PlanTier.PROFESSIONAL

    def test_is_available_for_plan(self):
        cap = Capability(
            id="pro_cap",
            name="Pro Capability",
            description="Professional only",
            category=CapabilityCategory.ANALYTICS,
            minimum_plan=PlanTier.PROFESSIONAL,
        )
        assert cap.is_available_for_plan(PlanTier.PROFESSIONAL)
        assert cap.is_available_for_plan(PlanTier.ENTERPRISE)
        assert not cap.is_available_for_plan(PlanTier.STARTER)

    def test_disabled_capability(self):
        cap = Capability(
            id="disabled",
            name="Disabled",
            description="Disabled capability",
            category=CapabilityCategory.CORE,
            minimum_plan=PlanTier.STARTER,
            enabled=False,
        )
        assert not cap.is_available_for_plan(PlanTier.ENTERPRISE)


class TestCapabilityRegistry:
    """Tests for CapabilityRegistry."""

    @pytest.fixture
    def registry(self):
        """Fresh registry for each test."""
        registry = CapabilityRegistry()
        # Clear defaults for clean testing
        registry._capabilities.clear()
        return registry

    def test_register_and_get(self, registry):
        cap = Capability(
            id="test_cap",
            name="Test",
            description="Test capability",
            category=CapabilityCategory.CORE,
            minimum_plan=PlanTier.STARTER,
        )
        registry.register(cap)
        assert registry.get("test_cap") == cap
        assert "test_cap" in registry

    def test_unregister(self, registry):
        cap = Capability(
            id="test_cap",
            name="Test",
            description="Test",
            category=CapabilityCategory.CORE,
            minimum_plan=PlanTier.STARTER,
        )
        registry.register(cap)
        assert registry.unregister("test_cap")
        assert not registry.unregister("nonexistent")
        assert "test_cap" not in registry

    def test_list_by_category(self, registry):
        cap1 = Capability(id="a", name="A", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER)
        cap2 = Capability(id="b", name="B", desc="", category=CapabilityCategory.ANALYTICS, minimum_plan=PlanTier.STARTER)
        registry.register(cap1)
        registry.register(cap2)

        core_caps = registry.list_by_category(CapabilityCategory.CORE)
        assert len(core_caps) == 1
        assert core_caps[0].id == "a"

    def test_get_capabilities_for_plan(self, registry):
        starter_cap = Capability(id="starter", name="Starter", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER)
        pro_cap = Capability(id="pro", name="Pro", desc="", category=CapabilityCategory.ANALYTICS, minimum_plan=PlanTier.PROFESSIONAL)
        enterprise_cap = Capability(id="enterprise", name="Enterprise", desc="", category=CapabilityCategory.ADVANCED, minimum_plan=PlanTier.ENTERPRISE)
        registry.register(starter_cap)
        registry.register(pro_cap)
        registry.register(enterprise_cap)

        starter_caps = registry.get_capabilities_for_plan(PlanTier.STARTER)
        pro_caps = registry.get_capabilities_for_plan(PlanTier.PROFESSIONAL)
        enterprise_caps = registry.get_capabilities_for_plan(PlanTier.ENTERPRISE)

        assert len(starter_caps) == 1
        assert len(pro_caps) == 2
        assert len(enterprise_caps) == 3

    def test_dependency_resolution(self, registry):
        cap_a = Capability(id="a", name="A", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER)
        cap_b = Capability(id="b", name="B", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER, dependencies=("a",))
        cap_c = Capability(id="c", name="C", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER, dependencies=("b",))
        registry.register(cap_a)
        registry.register(cap_b)
        registry.register(cap_c)

        resolved = registry.resolve_dependencies({"c"})
        assert resolved == {"a", "b", "c"}

    def test_check_dependencies(self, registry):
        cap_a = Capability(id="a", name="A", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER)
        cap_b = Capability(id="b", name="B", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER, dependencies=("a",))
        registry.register(cap_a)
        registry.register(cap_b)

        missing = registry.check_dependencies("b", {"a"})
        assert missing == ()

        missing = registry.check_dependencies("b", set())
        assert missing == ("a",)

    def test_org_override(self, registry):
        cap = Capability(id="test", name="Test", desc="", category=CapabilityCategory.CORE, minimum_plan=PlanTier.STARTER)
        registry.register(cap)

        # Set org override - disabled
        disabled = Capability(
            id="test", name="Test", desc="", category=CapabilityCategory.CORE,
            minimum_plan=PlanTier.STARTER, enabled=False
        )
        registry.set_org_override("org1", disabled)

        effective = registry.get_effective_capability("org1", "test")
        assert effective is not None
        assert not effective.enabled

        # Global still enabled
        global_cap = registry.get("test")
        assert global_cap.enabled


class TestLicenseManager:
    """Tests for LicenseManager."""

    @pytest.fixture
    def license_manager(self):
        return LicenseManager()

    @pytest.fixture
    def org_id(self):
        return uuid4()

    def test_get_plan_definition(self, license_manager):
        starter = license_manager.get_plan_definition(PlanTier.STARTER)
        assert starter.tier == PlanTier.STARTER
        assert "chat" in starter.capabilities
        assert "sql_engine" in starter.capabilities

    def test_list_plans(self, license_manager):
        plans = license_manager.list_plans()
        assert len(plans) == 4  # STARTER, PROFESSIONAL, ENTERPRISE, TRIAL

    def test_load_license_defaults_to_trial(self, license_manager, org_id):
        license_info = license_manager.load_license(org_id)
        assert license_info.plan == PlanTier.TRIAL
        assert license_info.status == LicenseStatus.TRIAL

    def test_check_capability_available(self, license_manager, org_id):
        # TRIAL has all PROFESSIONAL capabilities
        resolution = license_manager.check_capability(org_id, "python_engine")
        assert resolution.available
        assert resolution.reason is None

    def test_check_capability_not_in_plan(self, license_manager, org_id):
        # STARTER doesn't have python_engine
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
        )

        resolution = license_manager.check_capability(org_id, "python_engine")
        assert not resolution.available
        assert "Requires professional plan" in resolution.reason

    def test_check_capability_missing_dependency(self, license_manager, org_id):
        # Register a capability with dependency
        from app.platform.capabilities.registry import get_capability_registry
        registry = get_capability_registry()
        cap = Capability(
            id="dependent_cap",
            name="Dependent",
            desc="",
            category=CapabilityCategory.ANALYTICS,
            minimum_plan=PlanTier.PROFESSIONAL,
            dependencies=("missing_dep",),
        )
        registry.register(cap)

        resolution = license_manager.check_capability(org_id, "dependent_cap")
        assert not resolution.available
        assert "missing_dep" in str(resolution.missing_dependencies)

    def test_can_upgrade(self, license_manager):
        assert license_manager.can_upgrade(PlanTier.STARTER, PlanTier.PROFESSIONAL)
        assert license_manager.can_upgrade(PlanTier.PROFESSIONAL, PlanTier.ENTERPRISE)
        assert license_manager.can_upgrade(PlanTier.TRIAL, PlanTier.ENTERPRISE)
        assert not license_manager.can_upgrade(PlanTier.PROFESSIONAL, PlanTier.STARTER)
        assert not license_manager.can_upgrade(PlanTier.ENTERPRISE, PlanTier.PROFESSIONAL)

    def test_can_downgrade(self, license_manager):
        assert license_manager.can_downgrade(PlanTier.PROFESSIONAL, PlanTier.STARTER)
        assert license_manager.can_downgrade(PlanTier.ENTERPRISE, PlanTier.PROFESSIONAL)
        assert not license_manager.can_downgrade(PlanTier.STARTER, PlanTier.PROFESSIONAL)

    def test_upgrade_plan(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
        )

        updated = license_manager.upgrade_plan(org_id, PlanTier.PROFESSIONAL)
        assert updated.plan == PlanTier.PROFESSIONAL
        assert updated.status == LicenseStatus.ACTIVE

    def test_downgrade_plan(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.PROFESSIONAL,
            status=LicenseStatus.ACTIVE,
        )

        updated = license_manager.downgrade_plan(org_id, PlanTier.STARTER)
        assert updated.plan == PlanTier.STARTER

    def test_downgrade_blocks_critical_capabilities(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.ENTERPRISE,
            status=LicenseStatus.ACTIVE,
        )

        # Enterprise has audit_logs, STARTER doesn't
        with pytest.raises(Exception) as exc:
            license_manager.downgrade_plan(org_id, PlanTier.STARTER)
        assert "audit_logs" in str(exc.value) or "DowngradeNotAllowedError" in str(type(exc.value))

    def test_start_trial(self, license_manager, org_id):
        trial = license_manager.start_trial(org_id, trial_days=30)
        assert trial.status == LicenseStatus.TRIAL
        assert trial.plan == PlanTier.TRIAL
        assert trial.days_remaining == 30

    def test_extend_trial(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.TRIAL,
            status=LicenseStatus.TRIAL,
            trial_ends_at=datetime.now(timezone.utc) + timedelta(days=14),
        )

        extended = license_manager.extend_trial(org_id, 7)
        assert extended.days_remaining == 21

    def test_check_expiration_trial(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.TRIAL,
            status=LicenseStatus.TRIAL,
            trial_ends_at=datetime.now(timezone.utc) - timedelta(days=1),
        )

        expired = license_manager.check_expiration(org_id)
        assert expired.status == LicenseStatus.EXPIRED
        assert expired.plan == PlanTier.STARTER  # Falls back to starter

    def test_check_expiration_active_grace(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.PROFESSIONAL,
            status=LicenseStatus.ACTIVE,
            subscription_ends_at=datetime.now(timezone.utc) - timedelta(days=1),
        )

        grace = license_manager.check_expiration(org_id)
        assert grace.status == LicenseStatus.GRACE_PERIOD

    def test_renew_subscription(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.PROFESSIONAL,
            status=LicenseStatus.GRACE_PERIOD,
            grace_period_ends_at=datetime.now(timezone.utc) - timedelta(days=1),
        )

        new_end = datetime.now(timezone.utc) + timedelta(days=30)
        renewed = license_manager.renew_subscription(org_id, new_end)
        assert renewed.status == LicenseStatus.ACTIVE
        assert renewed.subscription_ends_at == new_end

    def test_get_limit(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
        )

        limit = license_manager.get_limit(org_id, "max_users")
        assert limit == 5

    def test_check_limit(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
        )

        assert license_manager.check_limit(org_id, "max_users", 3)  # Under limit
        assert not license_manager.check_limit(org_id, "max_users", 10)  # Over limit
        assert license_manager.check_limit(org_id, "unlimited", 1000)  # No limit

    def test_is_feature_enabled(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.ENTERPRISE,
            status=LicenseStatus.ACTIVE,
        )

        assert license_manager.is_feature_enabled(org_id, "sso")
        assert not license_manager.is_feature_enabled(org_id, "nonexistent")

    def test_quota_info(self, license_manager, org_id):
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
            seats=5,
            used_seats=2,
        )

        quota = license_manager.get_quota_info(org_id)
        assert quota["plan"] == "starter"
        assert quota["limits"]["max_users"] == 5
        assert quota["current_usage"]["users"] == 2


class TestSupervisorIntegration:
    """Tests for Supervisor capability gate integration."""

    @pytest.fixture
    def gate(self):
        return SupervisorCapabilityGate()

    @pytest.fixture
    def org_id(self):
        return uuid4()

    def test_check_task_capabilities_success(self, gate, org_id):
        result, details = gate.can_execute_task(
            org_id, ["sql_engine", "python_engine"]
        )
        assert result is True
        assert len(details) == 2

    def test_check_task_capabilities_partial(self, gate, org_id):
        # STARTER doesn't have python_engine
        gate._license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id,
            plan=PlanTier.STARTER,
            status=LicenseStatus.ACTIVE,
        )

        result, details = gate.can_execute_task(
            org_id, ["sql_engine", "python_engine"]
        )
        assert result is False
        # One available, one not
        available = [d for d in details if d.allowed]
        unavailable = [d for d in details if not d.allowed]
        assert len(available) == 1
        assert len(unavailable) == 1

    def test_get_required_capabilities_for_agent(self, gate):
        caps = gate.get_required_capabilities_for_agent("sql_agent")
        assert "sql_engine" in caps

        caps = gate.get_required_capabilities_for_agent("python_analysis_agent")
        assert "python_engine" in caps

    def test_check_agent_execution(self, gate, org_id):
        result, details = gate.check_agent_execution(org_id, "sql_agent")
        assert result is True

    def test_capability_gate_result_structure(self, gate, org_id):
        result = gate.check_tool_capabilities(org_id, "sql_engine")
        assert isinstance(result, CapabilityGateResult)
        assert result.capability_id == "sql_engine"
        assert result.allowed in (True, False)


class TestOrganizationIsolation:
    """Tests for organization-scoped capability isolation."""

    @pytest.fixture
    def license_manager(self):
        return LicenseManager()

    def test_separate_orgs_different_plans(self, license_manager):
        org1 = uuid4()
        org2 = uuid4()

        license_manager._license_cache[str(org1)] = LicenseInfo(
            organization_id=org1, plan=PlanTier.STARTER, status=LicenseStatus.ACTIVE
        )
        license_manager._license_cache[str(org2)] = LicenseInfo(
            organization_id=org2, plan=PlanTier.ENTERPRISE, status=LicenseStatus.ACTIVE
        )

        # STARTER doesn't have python_engine
        res1 = license_manager.check_capability(org1, "python_engine")
        assert not res1.available

        # ENTERPRISE has python_engine
        res2 = license_manager.check_capability(org2, "python_engine")
        assert res2.available

    def test_org_overrides_dont_leak(self, license_manager):
        org1 = uuid4()
        org2 = uuid4()

        license_manager._license_cache[str(org1)] = LicenseInfo(
            organization_id=org1, plan=PlanTier.STARTER, status=LicenseStatus.ACTIVE
        )
        license_manager._license_cache[str(org2)] = LicenseInfo(
            organization_id=org2, plan=PlanTier.STARTER, status=LicenseStatus.ACTIVE
        )

        # Enable python_engine for org1 only
        from app.platform.capabilities.registry import get_capability_registry
        registry = get_capability_registry()
        cap = Capability(
            id="python_engine", name="Python Engine", desc="",
            category=CapabilityCategory.ANALYTICS, minimum_plan=PlanTier.PROFESSIONAL,
            enabled=True
        )
        registry.register(cap)
        registry.set_org_override(str(org1), cap)

        # org1 can use it (override enabled)
        res1 = license_manager.check_capability(org1, "python_engine", enabled_capabilities={"python_engine"})
        # Actually, with org override, it should be available if enabled

        # org2 cannot (no override)
        res2 = license_manager.check_capability(org2, "python_engine")
        assert not res2.available


class TestPlanDefinitions:
    """Tests for plan definitions and capability mapping."""

    def test_starter_capabilities(self):
        starter = PLAN_DEFINITIONS[PlanTier.STARTER]
        assert "chat" in starter.capabilities
        assert "dashboard" in starter.capabilities
        assert "reports" in starter.capabilities
        assert "csv_upload" in starter.capabilities
        assert "sql_engine" in starter.capabilities
        assert "python_engine" not in starter.capabilities
        assert "graph_memory" not in starter.capabilities

    def test_professional_capabilities(self):
        pro = PLAN_DEFINITIONS[PlanTier.PROFESSIONAL]
        assert "python_engine" in pro.capabilities
        assert "research_engine" in pro.capabilities
        assert "warehouse_connectors" in pro.capabilities
        assert "rag" in pro.capabilities
        assert "api_access" in pro.capabilities
        assert "graph_memory" not in pro.capabilities

    def test_enterprise_capabilities(self):
        ent = PLAN_DEFINITIONS[PlanTier.ENTERPRISE]
        assert "graph_memory" in ent.capabilities
        assert "autonomous_agents" in ent.capabilities
        assert "sandbox_execution" in ent.capabilities
        assert "audit_logs" in ent.capabilities
        assert "rbac" in ent.capabilities
        assert "compliance" in ent.capabilities

    def test_trial_capabilities(self):
        trial = PLAN_DEFINITIONS[PlanTier.TRIAL]
        # Trial should have professional-level capabilities
        assert "python_engine" in trial.capabilities
        assert "warehouse_connectors" in trial.capabilities

    def test_plan_limits(self):
        starter = PLAN_DEFINITIONS[PlanTier.STARTER]
        pro = PLAN_DEFINITIONS[PlanTier.PROFESSIONAL]
        ent = PLAN_DEFINITIONS[PlanTier.ENTERPRISE]

        assert starter.limits["max_users"] == 5
        assert pro.limits["max_users"] == 25
        assert ent.limits["max_users"] == -1  # Unlimited

    def test_plan_features(self):
        starter = PLAN_DEFINITIONS[PlanTier.STARTER]
        pro = PLAN_DEFINITIONS[PlanTier.PROFESSIONAL]
        ent = PLAN_DEFINITIONS[PlanTier.ENTERPRISE]

        assert not starter.features["sso"]
        assert not pro.features["sso"]
        assert ent.features["sso"]

        assert not starter.features["audit_logs"]
        assert not pro.features["audit_logs"]
        assert ent.features["audit_logs"]


class TestConnectorMetadata:
    """Tests for connector metadata preparation."""

    def test_connector_metadata_list(self):
        from app.platform.organizations.service import CONNECTOR_METADATA
        assert len(CONNECTOR_METADATA) == 10

        # Check specific connectors
        connectors = {c.id: c for c in CONNECTOR_METADATA}
        assert "salesforce" in connectors
        assert "snowflake" in connectors
        assert "sap" in connectors
        assert "oracle" in connectors
        assert "hubspot" in connectors
        assert "workday" in connectors
        assert "google_analytics" in connectors
        assert "microsoft_dynamics" in connectors
        assert "powerbi" in connectors
        assert "tableau" in connectors

    def test_connector_plan_filtering(self):
        from app.platform.organizations.service import CONNECTOR_METADATA
        from app.platform.capabilities.models import PlanTier

        # STARTER connectors
        starter_connectors = [c for c in CONNECTOR_METADATA if PlanTier.STARTER.includes(c.minimum_plan)]
        assert any(c.id == "snowflake" for c in starter_connectors)
        assert any(c.id == "oracle" for c in starter_connectors)

        # PROFESSIONAL connectors
        pro_connectors = [c for c in CONNECTOR_METADATA if PlanTier.PROFESSIONAL.includes(c.minimum_plan)]
        assert any(c.id == "salesforce" for c in pro_connectors)
        assert any(c.id == "hubspot" for c in pro_connectors)

        # ENTERPRISE connectors
        ent_connectors = [c for c in CONNECTOR_METADATA if PlanTier.ENTERPRISE.includes(c.minimum_plan)]
        assert any(c.id == "sap" for c in ent_connectors)
        assert any(c.id == "workday" for c in ent_connectors)
        assert any(c.id == "microsoft_dynamics" for c in ent_connectors)


class TestFeatureGating:
    """Tests for feature gating across the platform."""

    @pytest.fixture
    def license_manager(self):
        return LicenseManager()

    def test_feature_gated_sso(self, license_manager):
        org_id = uuid4()
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.ENTERPRISE, status=LicenseStatus.ACTIVE
        )
        assert license_manager.is_feature_enabled(org_id, "sso")

        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.PROFESSIONAL, status=LicenseStatus.ACTIVE
        )
        assert not license_manager.is_feature_enabled(org_id, "sso")

    def test_feature_gated_audit_logs(self, license_manager):
        org_id = uuid4()
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.ENTERPRISE, status=LicenseStatus.ACTIVE
        )
        assert license_manager.is_feature_enabled(org_id, "audit_logs")

        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.PROFESSIONAL, status=LicenseStatus.ACTIVE
        )
        assert not license_manager.is_feature_enabled(org_id, "audit_logs")

    def test_feature_gated_custom_roles(self, license_manager):
        org_id = uuid4()
        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.ENTERPRISE, status=LicenseStatus.ACTIVE
        )
        assert license_manager.is_feature_enabled(org_id, "custom_roles")

        license_manager._license_cache[str(org_id)] = LicenseInfo(
            organization_id=org_id, plan=PlanTier.PROFESSIONAL, status=LicenseStatus.ACTIVE
        )
        assert not license_manager.is_feature_enabled(org_id, "custom_roles")


class TestSupervisorCapabilityCheck:
    """Tests for Supervisor capability integration."""

    def test_agent_required_capabilities_mapping(self):
        assert AGENT_REQUIRED_CAPABILITIES["sql_agent"] == ["sql_engine"]
        assert AGENT_REQUIRED_CAPABILITIES["python_analysis_agent"] == ["python_engine"]
        assert AGENT_REQUIRED_CAPABILITIES["visualization_agent"] == ["visualization_engine"]
        assert AGENT_REQUIRED_CAPABILITIES["report_agent"] == ["reports"]
        assert AGENT_REQUIRED_CAPABILITIES["research_agent"] == ["research_engine"]
        assert AGENT_REQUIRED_CAPABILITIES["executive_strategy_agent"] == ["advanced_reasoning"]
        assert AGENT_REQUIRED_CAPABILITIES["business_analyst_agent"] == []
        assert AGENT_REQUIRED_CAPABILITIES["recommendation_agent"] == []

    def test_agent_minimum_plan_mapping(self):
        assert AGENT_MINIMUM_PLAN["sql_agent"] == "starter"
        assert AGENT_MINIMUM_PLAN["python_analysis_agent"] == "professional"
        assert AGENT_MINIMUM_PLAN["research_agent"] == "professional"
        assert AGENT_MINIMUM_PLAN["executive_strategy_agent"] == "professional"
        assert AGENT_MINIMUM_PLAN["visualization_agent"] == "starter"
        assert AGENT_MINIMUM_PLAN["report_agent"] == "starter"

    def test_capability_check_result_structure(self):
        result = CapabilityCheckResult(allowed=True)
        assert result.allowed is True
        assert result.capability_id is None

        result = CapabilityCheckResult(
            allowed=False,
            capability_id="python_engine",
            reason="Requires professional plan",
            required_plan="professional",
            current_plan="starter",
        )
        assert result.allowed is False
        assert result.capability_id == "python_engine"
        assert result.required_plan == "professional"
        assert result.current_plan == "starter"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])