"""
Capability data models.

Defines the structure for platform capabilities, categories, and plan tiers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import UUID


class CapabilityCategory(str, Enum):
    """High-level capability categories for organization and UI grouping."""

    CORE = "core"                      # chat, dashboard, reports
    DATA_INGESTION = "data_ingestion"  # csv_upload, excel_upload, pdf_upload
    ANALYTICS = "analytics"            # sql_engine, python_engine, research_engine
    VISUALIZATION = "visualization"    # visualization_engine
    CONNECTORS = "connectors"          # warehouse_connectors, future connectors
    AI = "ai"                          # rag, graph_memory, autonomous_agents
    SECURITY = "security"              # audit_logs, rbac, compliance
    PLATFORM = "platform"              # api_access, scheduled_reports, notifications
    ADVANCED = "advanced"              # custom_dashboards, sandbox_execution, advanced_reasoning


class PlanTier(str, Enum):
    """Subscription plan tiers."""

    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    TRIAL = "trial"  # Special tier for trial period

    def hierarchy_rank(self) -> int:
        """Return numeric rank for plan comparison (higher = more features)."""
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


@dataclass(frozen=True, slots=True)
class Capability:
    """
    Platform capability definition.

    Every capability must have:
    - id: Unique identifier (slug)
    - name: Human-readable name
    - description: What this capability enables
    - category: High-level grouping
    - minimum_plan: Lowest plan tier that includes this capability
    - enabled: Whether the capability is globally active
    - dependencies: Other capability IDs that must be enabled
    - metadata: Extensible metadata for UI, limits, configuration
    """

    id: str
    name: str
    description: str
    category: CapabilityCategory
    minimum_plan: PlanTier
    enabled: bool = True
    dependencies: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # Normalize dependencies to tuple
        if isinstance(self.dependencies, list):
            object.__setattr__(self, "dependencies", tuple(self.dependencies))

    def is_available_for_plan(self, plan: PlanTier) -> bool:
        """Check if this capability is available for the given plan tier."""
        return self.enabled and plan.includes(self.minimum_plan)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "minimum_plan": self.minimum_plan.value,
            "enabled": self.enabled,
            "dependencies": list(self.dependencies),
            "metadata": self.metadata,
        }


# Default capability definitions - configuration driven
DEFAULT_CAPABILITIES: dict[str, Capability] = {
    # Core capabilities
    "chat": Capability(
        id="chat",
        name="AI Chat",
        description="Conversational AI for data analysis and insights",
        category=CapabilityCategory.CORE,
        minimum_plan=PlanTier.STARTER,
        metadata={"icon": "MessageSquare", "endpoint": "/chat"},
    ),
    "dashboard": Capability(
        id="dashboard",
        name="Dashboards",
        description="Interactive dashboards with real-time data visualization",
        category=CapabilityCategory.CORE,
        minimum_plan=PlanTier.STARTER,
        metadata={"icon": "LayoutDashboard", "endpoint": "/dashboards"},
    ),
    "reports": Capability(
        id="reports",
        name="Reports",
        description="Automated and on-demand analytical reports",
        category=CapabilityCategory.CORE,
        minimum_plan=PlanTier.STARTER,
        metadata={"icon": "FileText", "endpoint": "/reports"},
    ),

    # Data ingestion
    "csv_upload": Capability(
        id="csv_upload",
        name="CSV Upload",
        description="Upload and analyze CSV files",
        category=CapabilityCategory.DATA_INGESTION,
        minimum_plan=PlanTier.STARTER,
        metadata={"icon": "FileSpreadsheet", "max_file_size_mb": 100},
    ),
    "excel_upload": Capability(
        id="excel_upload",
        name="Excel Upload",
        description="Upload and analyze Excel spreadsheets",
        category=CapabilityCategory.DATA_INGESTION,
        minimum_plan=PlanTier.STARTER,
        metadata={"icon": "FileSpreadsheet", "max_file_size_mb": 100},
    ),
    "pdf_upload": Capability(
        id="pdf_upload",
        name="PDF Upload",
        description="Upload and extract data from PDF documents",
        category=CapabilityCategory.DATA_INGESTION,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"icon": "FileText", "max_file_size_mb": 50},
    ),

    # Analytics engines
    "sql_engine": Capability(
        id="sql_engine",
        name="SQL Engine",
        description="Natural language to SQL with multi-warehouse support",
        category=CapabilityCategory.ANALYTICS,
        minimum_plan=PlanTier.STARTER,
        metadata={"connectors": ["postgres", "mysql", "snowflake", "bigquery", "redshift", "sqlserver"]},
    ),
    "python_engine": Capability(
        id="python_engine",
        name="Python Analytics Engine",
        description="Advanced statistical analysis, ML, and forecasting",
        category=CapabilityCategory.ANALYTICS,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"analysis_types": ["profiling", "statistics", "correlation", "regression", "forecasting", "clustering", "anomaly_detection", "time_series", "hypothesis_testing", "feature_engineering", "recommendation"]},
    ),
    "research_engine": Capability(
        id="research_engine",
        name="Research Engine",
        description="Web research and external data enrichment",
        category=CapabilityCategory.ANALYTICS,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"sources": ["web", "api", "documents"]},
    ),

    # Visualization
    "visualization_engine": Capability(
        id="visualization_engine",
        name="Visualization Engine",
        description="Automatic chart generation and interactive visualizations",
        category=CapabilityCategory.VISUALIZATION,
        minimum_plan=PlanTier.STARTER,
        metadata={"chart_types": ["bar", "line", "area", "scatter", "heatmap", "funnel", "pie", "table"]},
    ),

    # Connectors
    "warehouse_connectors": Capability(
        id="warehouse_connectors",
        name="Data Warehouse Connectors",
        description="Connect to cloud data warehouses",
        category=CapabilityCategory.CONNECTORS,
        minimum_plan=PlanTier.PROFESSIONAL,
        dependencies=("sql_engine",),
        metadata={
            "supported": ["postgres", "mysql", "snowflake", "bigquery", "redshift", "sqlserver", "oracle"],
            "configuration_required": True,
        },
    ),

    # AI capabilities
    "rag": Capability(
        id="rag",
        name="Retrieval-Augmented Generation",
        description="Document search and knowledge retrieval for contextual answers",
        category=CapabilityCategory.AI,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"vector_stores": ["pgvector", "pinecone", "weaviate"]},
    ),
    "graph_memory": Capability(
        id="graph_memory",
        name="Graph Memory",
        description="Persistent knowledge graph with entity relationships",
        category=CapabilityCategory.AI,
        minimum_plan=PlanTier.ENTERPRISE,
        dependencies=("rag",),
        metadata={"backend": "in_memory"},
    ),
    "autonomous_agents": Capability(
        id="autonomous_agents",
        name="Autonomous Agents",
        description="Multi-agent workflows for complex analytical tasks",
        category=CapabilityCategory.AI,
        minimum_plan=PlanTier.ENTERPRISE,
        metadata={"max_parallel_agents": 5},
    ),
    "sandbox_execution": Capability(
        id="sandbox_execution",
        name="Sandbox Code Execution",
        description="Secure isolated code execution environment",
        category=CapabilityCategory.ADVANCED,
        minimum_plan=PlanTier.ENTERPRISE,
        metadata={"timeout_seconds": 300, "memory_limit_mb": 512},
    ),
    "advanced_reasoning": Capability(
        id="advanced_reasoning",
        name="Advanced Reasoning",
        description="Multi-step reasoning with chain-of-thought validation",
        category=CapabilityCategory.ADVANCED,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"max_steps": 10},
    ),

    # Security & Compliance
    "audit_logs": Capability(
        id="audit_logs",
        name="Audit Logs",
        description="Comprehensive activity logging for compliance",
        category=CapabilityCategory.SECURITY,
        minimum_plan=PlanTier.ENTERPRISE,
        metadata={"retention_days": 365},
    ),
    "rbac": Capability(
        id="rbac",
        name="Role-Based Access Control",
        description="Fine-grained permissions and custom roles",
        category=CapabilityCategory.SECURITY,
        minimum_plan=PlanTier.ENTERPRISE,
        metadata={"custom_roles": True},
    ),
    "compliance": Capability(
        id="compliance",
        name="Compliance Reporting",
        description="SOC2, GDPR, HIPAA compliance features",
        category=CapabilityCategory.SECURITY,
        minimum_plan=PlanTier.ENTERPRISE,
        dependencies=("audit_logs", "rbac"),
        metadata={"frameworks": ["SOC2", "GDPR", "HIPAA"]},
    ),

    # Platform features
    "api_access": Capability(
        id="api_access",
        name="API Access",
        description="Programmatic access via REST API and SDKs",
        category=CapabilityCategory.PLATFORM,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"rate_limit": "1000/min"},
    ),
    "scheduled_reports": Capability(
        id="scheduled_reports",
        name="Scheduled Reports",
        description="Automated report generation and delivery",
        category=CapabilityCategory.PLATFORM,
        minimum_plan=PlanTier.PROFESSIONAL,
        dependencies=("reports",),
        metadata={"schedules": ["daily", "weekly", "monthly", "cron"]},
    ),
    "notifications": Capability(
        id="notifications",
        name="Notifications",
        description="Real-time alerts and notifications",
        category=CapabilityCategory.PLATFORM,
        minimum_plan=PlanTier.PROFESSIONAL,
        metadata={"channels": ["email", "slack", "webhook", "teams"]},
    ),

    # Advanced platform
    "custom_dashboards": Capability(
        id="custom_dashboards",
        name="Custom Dashboards",
        description="Build and share custom interactive dashboards",
        category=CapabilityCategory.ADVANCED,
        minimum_plan=PlanTier.PROFESSIONAL,
        dependencies=("dashboard", "visualization_engine"),
        metadata={"max_widgets": 50, "sharing": True},
    ),
}