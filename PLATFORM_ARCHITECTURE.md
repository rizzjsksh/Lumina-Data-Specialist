# Platform & Licensing Layer Architecture

**Version:** 1.0  
**Generated:** 2026-07-15  
**Status:** Implemented in `app/platform/`

---

## Overview

The Platform & Licensing Layer is a new architectural layer added to the Lumina Data Specialist backend that enables SaaS-style plan management (Starter, Professional, Enterprise) with capability-based feature gating. It integrates seamlessly with the existing Tool Registry, Capability Router, and LangGraph Supervisor without modifying their core logic.

### Design Principles

1. **Configuration-Driven** — Plans and capabilities defined as data, not code
2. **Non-Invasive** — Extends existing architecture without rewriting core components
3. **Organization-Scoped** — All checks are tenant-isolated
4. **Future-Proof** — Prepared for billing (Stripe), RBAC, quotas, and seat licensing
5. **Graceful Degradation** — Missing capabilities return structured errors, not crashes

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           PLATFORM LAYER                                  │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐ │
│  │ Capability      │  │ License         │  │ Organization            │ │
│  │ Registry        │  │ Manager         │  │ Settings                │ │
│  │                 │  │                 │  │                         │ │
│  │ • 27 capabilities│  │ • Plan defs     │  │ • AI preferences        │ │
│  │ • 9 categories  │  │ • Upgrade/down  │  │ • Connectors            │ │
│  │ • Plan mapping  │  │ • Trial mgmt    │  │ • Security              │ │
│  │ • Dependencies  │  │ • Expiration    │  │ • Branding              │ │
│  │ • Org overrides │  │ • Limits/quotas │  │ • Retention             │ │
│  └────────┬────────┘  └────────┬────────┘  └───────────┬─────────────┘ │
│           │                    │                        │              │
│           └────────────────────┼────────────────────────┘              │
│                                ▼                                       │
│                    ┌─────────────────────────┐                         │
│                    │    API Router           │                         │
│                    │  /platform/* (6 endpoints)                          │
│                    └───────────┬─────────────┘                         │
└────────────────────────────────┼────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                        ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│ Tool Registry │      │ Capability    │      │ LangGraph     │
│ (Executor)    │      │ Router        │      │ Supervisor    │
│               │      │               │      │ (Gate)        │
│ • min_plan    │      │ • keyword     │      │               │
│ • required_   │      │   classifier  │      │ • pre-task    │
│   caps        │      │ • scoring     │      │   capability  │
│ • check at    │      │ • permission  │      │   check       │
│   execute     │      │   filter      │      │ • structured  │
│               │      │               │      │   error       │
└───────────────┘      └───────────────┘      └───────────────┘
```

---

## Capability Registry

### Location
`app/platform/capabilities/`

### Core Components

| File | Purpose |
|------|---------|
| `models.py` | `Capability`, `CapabilityCategory`, `PlanTier`, `DEFAULT_CAPABILITIES` |
| `registry.py` | `CapabilityRegistry` — CRUD, plan filtering, dependency resolution, org overrides |
| `supervisor_integration.py` | `SupervisorCapabilityGate` — pre-execution checks for Supervisor/agents |

### Capability Model

Every capability has:

```python
@dataclass(frozen=True, slots=True)
class Capability:
    id: str                          # Unique slug (e.g., "sql_engine")
    name: str                        # Human name ("SQL Engine")
    description: str                 # What it enables
    category: CapabilityCategory     # CORE, ANALYTICS, CONNECTORS, etc.
    minimum_plan: PlanTier           # STARTER, PROFESSIONAL, ENTERPRISE
    enabled: bool = True             # Global on/off
    dependencies: tuple[str, ...]    # Other capability IDs required
    metadata: dict[str, Any]         # Extensible UI/config data
```

### Capability Categories (9)

| Category | Capabilities | Description |
|----------|--------------|-------------|
| **CORE** | chat, dashboard, reports | Base platform features |
| **DATA_INGESTION** | csv_upload, excel_upload, pdf_upload | File upload & parsing |
| **ANALYTICS** | sql_engine, python_engine, research_engine | Data processing engines |
| **VISUALIZATION** | visualization_engine | Chart generation |
| **CONNECTORS** | warehouse_connectors | Data warehouse connections |
| **AI** | rag, graph_memory, autonomous_agents | AI/ML features |
| **SECURITY** | audit_logs, rbac, compliance | Enterprise security |
| **PLATFORM** | api_access, scheduled_reports, notifications | Platform utilities |
| **ADVANCED** | custom_dashboards, sandbox_execution, advanced_reasoning | Power features |

### Plan Tiers (4)

| Tier | Rank | Includes |
|------|------|----------|
| TRIAL | 0 | Full Professional for 14 days |
| STARTER | 1 | Core + SQL + CSV/Excel + basic viz |
| PROFESSIONAL | 2 | + Python Engine, Research, RAG, API, Scheduling, Custom Dashboards |
| ENTERPRISE | 3 | + Graph Memory, Autonomous Agents, Sandbox, Audit, RBAC, Compliance |

**Upgrade Rule:** `plan.includes(other_plan)` → `plan.hierarchy_rank() >= other.hierarchy_rank()`

### Default Capabilities (27)

| ID | Name | Category | Min Plan | Dependencies |
|----|------|----------|----------|--------------|
| chat | AI Chat | CORE | STARTER | — |
| dashboard | Dashboards | CORE | STARTER | — |
| reports | Reports | CORE | STARTER | — |
| csv_upload | CSV Upload | DATA_INGESTION | STARTER | — |
| excel_upload | Excel Upload | DATA_INGESTION | STARTER | — |
| pdf_upload | PDF Upload | DATA_INGESTION | PROFESSIONAL | — |
| sql_engine | SQL Engine | ANALYTICS | STARTER | — |
| python_engine | Python Analytics Engine | ANALYTICS | PROFESSIONAL | — |
| research_engine | Research Engine | ANALYTICS | PROFESSIONAL | — |
| visualization_engine | Visualization Engine | VISUALIZATION | STARTER | — |
| warehouse_connectors | Warehouse Connectors | CONNECTORS | PROFESSIONAL | sql_engine |
| rag | Retrieval-Augmented Generation | AI | PROFESSIONAL | — |
| graph_memory | Graph Memory | AI | ENTERPRISE | rag |
| autonomous_agents | Autonomous Agents | AI | ENTERPRISE | — |
| sandbox_execution | Sandbox Code Execution | ADVANCED | ENTERPRISE | — |
| advanced_reasoning | Advanced Reasoning | ADVANCED | PROFESSIONAL | — |
| audit_logs | Audit Logs | SECURITY | ENTERPRISE | — |
| rbac | Role-Based Access Control | SECURITY | ENTERPRISE | — |
| compliance | Compliance Reporting | SECURITY | ENTERPRISE | audit_logs, rbac |
| api_access | API Access | PLATFORM | PROFESSIONAL | — |
| scheduled_reports | Scheduled Reports | PLATFORM | PROFESSIONAL | reports |
| notifications | Notifications | PLATFORM | PROFESSIONAL | — |
| custom_dashboards | Custom Dashboards | ADVANCED | PROFESSIONAL | dashboard, visualization_engine |

### Registry Features

```python
registry = get_capability_registry()

# Plan-based filtering
caps = registry.get_capabilities_for_plan(PlanTier.PROFESSIONAL)

# Dependency resolution
all_needed = registry.resolve_dependencies({"graph_memory"})  # → {"rag", "graph_memory"}

# Missing dependency check
missing = registry.check_dependencies("graph_memory", {"rag"})  # → ()

# Organization overrides
registry.set_org_override("org_123", Capability(id="reports", enabled=False))

# Availability check (used by LicenseManager)
resolution = registry.check_availability(
    capability_id="python_engine",
    org_plan=PlanTier.STARTER,
    org_id="org_123",
    enabled_capabilities={"chat", "dashboard"}
)
# resolution.available = False
# resolution.reason = "Requires professional plan or higher"
```

---

## License Manager

### Location
`app/platform/licensing/manager.py`

### Core Components

| Class | Purpose |
|-------|---------|
| `LicenseInfo` | Immutable org license state (plan, status, dates, seats) |
| `PlanDefinition` | Plan metadata (capabilities, limits, features, pricing) |
| `LicenseManager` | Central authority for loading, checking, upgrading licenses |
| `LicenseStatus` | ACTIVE, TRIAL, EXPIRED, CANCELLED, SUSPENDED, GRACE_PERIOD |

### Plan Definitions (Configuration-Driven)

```python
PLAN_DEFINITIONS = {
    PlanTier.STARTER: PlanDefinition(
        tier=PlanTier.STARTER,
        name="Starter",
        monthly_price_usd=49.0,
        capabilities=("chat", "dashboard", "reports", "csv_upload", "excel_upload", "sql_engine", "visualization_engine"),
        limits={"max_users": 5, "max_queries_per_month": 500, "max_storage_gb": 10},
        features={"sso": False, "audit_logs": False, "custom_roles": False},
    ),
    PlanTier.PROFESSIONAL: PlanDefinition(
        tier=PlanTier.PROFESSIONAL,
        name="Professional",
        monthly_price_usd=199.0,
        capabilities=(...),  # 17 capabilities
        limits={"max_users": 25, "max_queries_per_month": 10000, "max_storage_gb": 100},
        features={"dedicated_support": True},
    ),
    PlanTier.ENTERPRISE: PlanDefinition(
        tier=PlanTier.ENTERPRISE,
        name="Enterprise",
        monthly_price_usd=None,  # Custom
        capabilities=(...),  # All 23 capabilities
        limits={"max_users": -1, "max_queries_per_month": -1, "max_storage_gb": -1},  # Unlimited
        features={"sso": True, "audit_logs": True, "custom_roles": True, "data_residency": True},
    ),
    PlanTier.TRIAL: PlanDefinition(
        tier=PlanTier.TRIAL,
        name="Free Trial",
        monthly_price_usd=0.0,
        capabilities=(...),  # Professional features
        limits={"max_users": 5, "max_queries_per_month": 500, "max_storage_gb": 10},
    ),
}
```

### License Manager API

```python
lm = get_license_manager()

# Load/get license (from DB + cache)
license_info = lm.load_license(org_id)

# Capability gating (primary integration point)
resolution = lm.check_capability(org_id, "python_engine")
# CapabilityResolution(available=True/False, reason="...", required_plan=..., current_plan=...)

# Batch check
results = lm.check_capabilities(org_id, ["python_engine", "rag", "sql_engine"])

# Get available capabilities for UI
available = lm.get_available_capabilities(org_id)

# Plan changes
lm.upgrade_plan(org_id, PlanTier.PROFESSIONAL, billing_cycle="monthly", seats=10)
lm.downgrade_plan(org_id, PlanTier.STARTER)
lm.start_trial(org_id, trial_days=14)
lm.extend_trial(org_id, additional_days=7)
lm.convert_trial_to_paid(org_id, PlanTier.PROFESSIONAL)

# Expiration handling
lm.check_expiration(org_id)  # Updates status to EXPIRED/GRACE_PERIOD
lm.renew_subscription(org_id, new_period_end)

# Limits & quotas
within_limit = lm.check_limit(org_id, "max_queries_per_month", current_usage=150)
limit_value = lm.get_limit(org_id, "max_users")
quota_info = lm.get_quota_info(org_id)

# Feature flags
sso_enabled = lm.is_feature_enabled(org_id, "sso")

# Future billing integration
billing_portal_data = lm.prepare_billing_portal_session(org_id)
lm.handle_billing_webhook("invoice.payment_succeeded", stripe_event_data)
```

### License Status Flow

```
TRIAL (14 days)
    │
    ├─→ Expired → EXPIRED → STARTER (fallback)
    │
    └─→ Convert → ACTIVE (paid)
                    │
                    ├─→ Renewed → ACTIVE
                    │
                    ├─→ Payment Failed → GRACE_PERIOD (7 days)
                    │       │
                    │       ├─→ Paid → ACTIVE
                    │       └─→ Not Paid → EXPIRED
                    │
                    └─→ Cancelled → CANCELLED
```

---

## Organization Settings

### Location
`app/platform/organizations/`

### Extended Organization Model

The `Organization` model (`app/models/models.py`) now includes:

| Field | Type | Purpose |
|-------|------|---------|
| `enabled_capabilities` | `list[str]` | Org-specific capability enables (overrides plan) |
| `disabled_capabilities` | `list[str]` | Org-specific capability disables |
| `ai_provider_preferences` | `dict` | Preferred AI providers per use case |
| `default_llm_provider` | `str` | Default LLM provider |
| `default_llm_model` | `str` | Default LLM model |
| `memory_backend` | `str` | "cognee", "in_memory", etc. |
| `preferred_connectors` | `list[str]` | Connector IDs |
| `security_settings` | `dict` | MFA, session timeout, IP allowlist, SSO config |
| `branding` | `dict` | Logo, colors, company name |
| `timezone` | `str` | Default "UTC" |
| `locale` | `str` | Default "en-US" |
| `retention_policy` | `dict` | Data retention days per type |
| `license_status` | `str` | "trial", "active", "expired", etc. |
| `trial_ends_at` | `datetime` | Trial expiration |
| `subscription_ends_at` | `datetime` | Paid subscription end |
| `billing_cycle` | `str` | "monthly" / "yearly" |
| `seats` | `int` | Licensed seats |
| `stripe_customer_id` | `str` | Future Stripe integration |
| `stripe_subscription_id` | `str` | Future Stripe integration |

### Organization Settings Service

```python
service = OrganizationSettingsService(session)

# Get complete settings
settings = await service.get_settings(org_id)

# Update settings (validates capabilities exist)
updated = await service.update_settings(org_id, OrganizationSettingsUpdate(
    enabled_capabilities=["custom_capability"],
    ai_provider_preferences={"default": "openai", "reasoning": "anthropic"},
    default_llm_model="gpt-4o",
    security_settings={"require_mfa": True, "session_timeout_minutes": 30},
))

# Get available connectors for org's plan
connectors = await service.get_connectors(org_id)

# Quota check
await service.check_limit(org_id, "max_queries_per_month", 1000)
```

### Connector Metadata (Preparation Only)

10 connectors defined in `CONNECTOR_METADATA` — no implementations:

| Connector | Category | Min Plan | Status | Auth Type |
|-----------|----------|----------|--------|-----------|
| salesforce | crm | PROFESSIONAL | coming_soon | oauth |
| snowflake | warehouse | PROFESSIONAL | available | oauth/key |
| sap | erp | ENTERPRISE | coming_soon | certificate |
| oracle | warehouse | PROFESSIONAL | available | basic |
| hubspot | crm | PROFESSIONAL | coming_soon | oauth |
| workday | erp | ENTERPRISE | coming_soon | oauth |
| google_analytics | analytics | STARTER | coming_soon | oauth |
| microsoft_dynamics | erp | ENTERPRISE | coming_soon | oauth |
| powerbi | bi | PROFESSIONAL | coming_soon | oauth |
| tableau | bi | PROFESSIONAL | coming_soon | oauth |

Each has `config_schema` (JSON Schema) for future configuration UI.

---

## API Endpoints

### Router
`app/platform/api.py` → mounted at `/platform` in `main.py`

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/platform/plans` | List all plans with capabilities, limits, pricing | ✅ |
| GET | `/platform/capabilities` | List all capabilities (filter by `category`, `plan`) | ✅ |
| GET | `/platform/license` | Current org license info | ✅ |
| PATCH | `/platform/license` | Upgrade/downgrade plan | ✅ |
| GET | `/platform/settings` | Full org settings | ✅ |
| PATCH | `/platform/settings` | Update org settings | ✅ |

### Utility Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/platform/capabilities/check/{capability_id}` | Check single capability |
| GET | `/platform/capabilities/available` | List available capabilities for org |
| GET | `/platform/connectors` | Available connectors for org's plan |
| GET | `/platform/quota` | Quota/limits info |
| POST | `/platform/quota/check` | Check specific limit |

### Example Requests/Responses

**GET /platform/plans**
```json
{
  "plans": [
    {
      "tier": "starter",
      "name": "Starter",
      "description": "For small teams...",
      "monthly_price_usd": 49.0,
      "yearly_price_usd": 490.0,
      "capabilities": ["chat", "dashboard", "reports", "csv_upload", "excel_upload", "sql_engine", "visualization_engine"],
      "limits": {"max_users": 5, "max_queries_per_month": 500, "max_storage_gb": 10},
      "features": {"sso": false, "audit_logs": false, "custom_roles": false}
    },
    ...
  ]
}
```

**GET /platform/license**
```json
{
  "organization_id": "uuid",
  "plan": "professional",
  "status": "active",
  "trial_ends_at": null,
  "subscription_ends_at": "2026-08-15T00:00:00Z",
  "billing_cycle": "monthly",
  "seats": 10,
  "used_seats": 7,
  "is_active": true,
  "is_trial": false,
  "is_expired": false,
  "days_remaining": 15,
  "effective_plan": "professional"
}
```

**PATCH /platform/license**
```json
// Request
{"plan": "enterprise", "billing_cycle": "yearly", "seats": 50}

// Response (updated license)
{"organization_id": "uuid", "plan": "enterprise", "status": "active", ...}
```

---

## Tool Registry Integration

### Changes to `app/tools/base.py`

```python
@dataclass
class ToolPermissions:
    allowed_roles: list[str] = field(default_factory=lambda: ["*"])
    denied_roles: list[str] = field(default_factory=list)
    min_billing_tier: str = "free"              # Existing: "free" | "pro" | "enterprise"
    org_scope: Literal["any", "own"] = "any"    # Existing
    
    # NEW: Platform Layer integration
    required_capabilities: list[str] = field(default_factory=list)  # Capability IDs
    minimum_plan: str = "starter"               # "starter" | "professional" | "enterprise"
```

### Changes to `app/tools/execution.py`

`ToolExecutor.execute()` now performs **capability + plan checks** before execution:

```python
# 2b. Platform & Licensing Layer - Capability check
if tool.required_capabilities:
    for cap_id in tool.required_capabilities:
        resolution = license_manager.check_capability(org_id, cap_id)
        if not resolution.available:
            return ToolExecutionResult(
                success=False,
                error=f"Required capability '{cap_id}' not available: {resolution.reason}",
                metadata={"capability": cap_id, "reason": resolution.reason, ...}
            )

# Check minimum plan
if hasattr(tool, 'minimum_plan') and tool.minimum_plan:
    caller_plan = PlanTier(license_info.effective_plan.value)
    required_plan = PlanTier(tool.minimum_plan)
    if not caller_plan.includes(required_plan):
        return ToolExecutionResult(
            success=False,
            error=f"Tool requires {required_plan.value} plan or higher",
            metadata={"required_plan": required_plan.value, "current_plan": caller_plan.value}
        )
```

### Tool Bootstrap Configuration

`app/tools/bootstrap.py` now configures each tool:

```python
_TOOL_PLATFORM_CONFIG = {
    # Starter tools
    SQLTool: {"required_capabilities": ["sql_engine"], "minimum_plan": "starter"},
    SQLEngineTool: {"required_capabilities": ["sql_engine"], "minimum_plan": "starter"},
    ChartTool: {"required_capabilities": ["visualization_engine"], "minimum_plan": "starter"},
    PDFTool: {"required_capabilities": ["reports"], "minimum_plan": "starter"},
    ExcelTool: {"required_capabilities": ["reports"], "minimum_plan": "starter"},
    CSVTool: {"required_capabilities": ["csv_upload"], "minimum_plan": "starter"},
    
    # Professional tools
    PythonEngineTool: {"required_capabilities": ["python_engine"], "minimum_plan": "professional"},
    ResearchTool: {"required_capabilities": ["research_engine"], "minimum_plan": "professional"},
    MemoryTool: {"required_capabilities": ["rag"], "minimum_plan": "professional"},
    EmailTool: {"required_capabilities": ["notifications"], "minimum_plan": "professional"},
    RESTAPITool: {"required_capabilities": ["api_access"], "minimum_plan": "professional"},
}
```

Applied automatically in `register_all_tools()` at startup.

---

## Supervisor Integration

### Location
`app/platform/capabilities/supervisor_integration.py`

### SupervisorCapabilityGate

A **read-only gate** that the Supervisor's `task_router_node` calls before dispatching tasks to specialist agents. The Supervisor itself is **unaware of billing implementation**.

```python
gate = get_supervisor_capability_gate()

# Check if task can execute
allowed, results = gate.can_execute_task(
    organization_id=org_id,
    required_capabilities=["python_engine", "advanced_reasoning"],
    enabled_capabilities={"chat", "dashboard", "sql_engine"}  # from org settings
)

if not allowed:
    # Return structured error to user
    for r in results:
        if not r.allowed:
            return AgentResponse(
                error=f"Capability '{r.capability_id}' unavailable: {r.reason}",
                required_plan=r.required_plan,
                upgrade_url="/platform/license"
            )
```

### Agent Capability Mapping

```python
AGENT_CAPABILITY_MAP = {
    "sql_agent": ["sql_engine"],
    "python_analysis_agent": ["python_engine"],
    "business_analyst_agent": ["sql_engine", "advanced_reasoning"],
    "visualization_agent": ["visualization_engine"],
    "report_agent": ["reports"],
    "recommendation_agent": ["advanced_reasoning"],
    "research_agent": ["research_engine"],
    "executive_strategy_agent": ["advanced_reasoning", "reports"],
}
```

### Tool Capability Check

```python
# Used by ToolExecutor (already integrated)
result = gate.check_tool_capabilities(org_id, "python_engine_tool")
# CapabilityGateResult(allowed=True/False, capability_id=..., reason=..., ...)
```

### Integration Point

In `app/agents/supervisor.py` → `task_router_node`:

```python
# Before: dispatch(task, state)
# After:
gate = get_supervisor_capability_gate()
required = gate.get_required_capabilities_for_agent(task.assigned_agent)
allowed, results = gate.can_execute_task(org_id, required, enabled_caps)
if not allowed:
    # Set error on task, route to error_recovery or response_builder with structured error
    task.error = format_capability_error(results)
    return {"tasks": tasks, "next_node": "error_recovery"}
```

The Supervisor **remains unaware** of plans, billing, or LicenseManager — it only knows "capability X is unavailable".

---

## Capability Router Integration

### Existing: `app/tools/capability_router.py`

The `CapabilityRouter` already exists and scores tools by:
1. Permission check
2. Health status
3. Version recency
4. Affinity hints

### Platform Layer Enhancement

The registry's `sync_with_tool_registry()` keeps capability ↔ tool mapping in sync:

```python
# In CapabilityRegistry
def sync_with_tool_registry(self, tool_manager):
    tool_caps = self.get_tool_capabilities()  # tool_id -> [capability_ids]
    registered_tools = set()
    for tool_id, caps in tool_caps.items():
        if tool_manager.registry.get(tool_id):
            registered_tools.update(caps)
    
    # Update capability enabled state based on tool availability
    for cap_id, cap in self._capabilities.items():
        if cap_id in tool_caps:
            tool_ids = [t for t, c in tool_caps.items() if cap_id in c]
            has_tool = any(tool_manager.registry.get(tid) for tid in tool_ids)
            if has_tool != cap.enabled:
                self._capabilities[cap_id] = Capability(..., enabled=has_tool, ...)
```

---

## Future Extensibility

### Billing Integration (Stripe)

```python
# LicenseManager already has:
lm.prepare_billing_portal_session(org_id)  # Returns Stripe portal data
lm.handle_billing_webhook(event_type, data)  # Processes Stripe events

# PlanDefinition includes:
stripe_price_id: str | None  # For Stripe Checkout/Portal
```

### RBAC Integration

```python
# Organization model has:
security_settings: dict  # Includes role definitions

# LicenseManager feature flags:
lm.is_feature_enabled(org_id, "custom_roles")  # → PlanDefinition.features["custom_roles"]

# Future: RoleRepository → per-user capability overrides
```

### Seat Licensing

```python
# LicenseInfo already tracks:
seats: int
used_seats: int

# PlanDefinition limits:
limits["max_users"] = 5 / 25 / -1 (unlimited)

# LicenseManager:
lm.check_limit(org_id, "max_users", current_users)  # Blocks invite
```

### Usage Quotas

```python
# PlanDefinition limits (examples):
limits = {
    "max_queries_per_month": 500,
    "max_storage_gb": 10,
    "max_data_sources": 3,
    "max_scheduled_reports": 0,
    "api_rate_limit": "100/min",
}

# LicenseManager:
lm.check_limit(org_id, "max_queries_per_month", current_month_queries)
lm.get_quota_info(org_id)  # For dashboard
```

### Custom Capabilities

```python
# Dynamic registration (e.g., from marketplace)
registry.register(Capability(
    id="custom_ml_training",
    name="Custom ML Training",
    description="Train custom models",
    category=CapabilityCategory.ADVANCED,
    minimum_plan=PlanTier.ENTERPRISE,
    metadata={"gpu_required": True, "max_duration_hours": 24}
))

# Org-specific enable
registry.set_org_override(org_id, Capability(..., enabled=True))
```

---

## Error Handling

### Capability Errors (Structured)

All capability checks return `CapabilityResolution` / `CapabilityGateResult`:

```python
@dataclass
class CapabilityGateResult:
    allowed: bool
    capability_id: str
    reason: str | None
    required_plan: PlanTier | None
    current_plan: PlanTier
    missing_dependencies: tuple[str, ...]
```

### API Error Responses

```json
// 403 Forbidden - Capability unavailable
{
  "success": false,
  "error": {
    "code": "capability_unavailable",
    "message": "Required capability 'python_engine' not available: Requires professional plan or higher (current: starter)",
    "status": 403,
    "details": {
      "capability": "python_engine",
      "reason": "Requires professional plan or higher",
      "required_plan": "professional",
      "current_plan": "starter"
    }
  }
}
```

### Tool Execution Errors

```json
// ToolExecutionResult when capability missing
{
  "tool_id": "python_engine_tool",
  "success": false,
  "error": "Required capability 'python_engine' not available: Requires professional plan or higher (current: starter)",
  "metadata": {
    "capability": "python_engine",
    "reason": "Requires professional plan or higher",
    "required_plan": "professional",
    "current_plan": "starter"
  }
}
```

---

## Testing

### Test Coverage

| Test File | Coverage |
|-----------|----------|
| `tests/platform/test_platform_layer.py` | PlanTier, Capability, Registry, LicenseManager, SupervisorGate |

### Key Test Cases

```python
def test_plan_hierarchy():
    assert PlanTier.ENTERPRISE.includes(PlanTier.PROFESSIONAL)
    assert not PlanTier.STARTER.includes(PlanTier.PROFESSIONAL)

def test_capability_plan_gating():
    cap = Capability(minimum_plan=PlanTier.PROFESSIONAL)
    assert cap.is_available_for_plan(PlanTier.ENTERPRISE)
    assert not cap.is_available_for_plan(PlanTier.STARTER)

def test_registry_dependency_resolution():
    resolved = registry.resolve_dependencies({"graph_memory"})
    assert "rag" in resolved  # graph_memory depends on rag

def test_license_manager_capability_check():
    resolution = lm.check_capability(org_id, "python_engine")
    assert not resolution.available  # STARTER doesn't have it

def test_license_upgrade_downgrade():
    lm.upgrade_plan(org_id, PlanTier.PROFESSIONAL)
    lm.downgrade_plan(org_id, PlanTier.STARTER)

def test_supervisor_gate():
    allowed, results = gate.can_execute_task(org_id, ["python_engine"])
    assert not allowed  # STARTER org
```

---

## File Summary

### New Files Created

```
app/platform/
├── __init__.py                           # Package exports
├── capabilities/
│   ├── __init__.py                       # Exports registry, models, supervisor
│   ├── models.py                         # Capability, CapabilityCategory, PlanTier, DEFAULT_CAPABILITIES
│   ├── registry.py                       # CapabilityRegistry (singleton)
│   └── supervisor_integration.py         # SupervisorCapabilityGate
├── licensing/
│   ├── __init__.py                       # Exports LicenseManager, PLAN_DEFINITIONS
│   └── manager.py                        # LicenseInfo, PlanDefinition, LicenseManager
├── organizations/
│   ├── __init__.py                       # Exports schemas, service
│   ├── schemas.py                        # Pydantic schemas for API
│   └── service.py                        # OrganizationSettingsService
├── schemas.py                            # API request/response schemas
├── api.py                                # 6 REST endpoints + utilities
```

### Modified Files

| File | Changes |
|------|---------|
| `app/models/models.py` | Extended `Organization` with 20+ platform fields |
| `app/tools/base.py` | Added `required_capabilities`, `minimum_plan` to `ToolPermissions` and `BaseTool` |
| `app/tools/execution.py` | Added capability/plan checks in `ToolExecutor.execute()` |
| `app/tools/bootstrap.py` | Configured platform permissions for all 12 tools |
| `app/main.py` | Mounted `/platform` router |
| `tests/platform/test_platform_layer.py` | Comprehensive test suite |

---

## Migration Notes

### Database
Run Alembic migration to add new columns to `organizations` table:

```bash
alembic revision --autogenerate -m "Add platform licensing fields to organizations"
alembic upgrade head
```

### Environment Variables
No new required variables. Optional for future billing:
```env
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_STARTER_PRICE_ID=
STRIPE_PROFESSIONAL_PRICE_ID=
```

### Backward Compatibility
- All existing endpoints unchanged
- Tools without `required_capabilities`/`minimum_plan` work as before (default: starter)
- Supervisor works without gate (gate returns `allowed=True` if no capabilities specified)
- LicenseManager defaults to TRIAL for unknown organizations

---

## Quick Reference

### Check Capability in Code

```python
from app.platform.licensing.manager import get_license_manager
from app.platform.capabilities.models import PlanTier

lm = get_license_manager()
resolution = lm.check_capability(org_id, "python_engine")

if not resolution.available:
    raise HTTPException(403, detail={
        "code": "capability_unavailable",
        "message": resolution.reason,
        "required_plan": resolution.required_plan.value,
        "current_plan": resolution.current_plan.value
    })
```

### Upgrade Organization Plan

```python
lm.upgrade_plan(org_id, PlanTier.PROFESSIONAL, billing_cycle="monthly", seats=10)
# Invalidates cache, updates DB
```

### Get Available Capabilities for UI

```python
available = lm.get_available_capabilities(org_id)
# Returns list of capability IDs
# Use with registry.get(cap_id).to_dict() for full details
```

### Supervisor Pre-Check

```python
from app.platform.capabilities.supervisor_integration import get_supervisor_capability_gate

gate = get_supervisor_capability_gate()
required = gate.get_required_capabilities_for_agent("python_analysis_agent")
# → ["python_engine"]

allowed, results = gate.can_execute_task(org_id, required)
if not allowed:
    # Return structured error to user
    pass
```

---

*End of Platform Architecture Documentation*