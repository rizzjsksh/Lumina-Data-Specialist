"""Auto-registration of all placeholder tools with the Tool Registry.

Importing this module (or calling :func:`register_all_tools`) installs every
built-in placeholder tool into the process-wide
:class:`~app.tools.registry.ToolRegistry`.

The Supervisor / specialist agents never call this directly — it runs at app
startup from ``app.core.lifespan``.
"""

from __future__ import annotations

from app.python_engine.tool import PythonEngineTool
from app.tools.adapters.chart_tool import ChartTool
from app.tools.adapters.csv_tool import CSVTool
from app.tools.adapters.email_tool import EmailTool
from app.tools.adapters.excel_tool import ExcelTool
from app.tools.adapters.memory_tool import MemoryTool
from app.tools.adapters.pdf_tool import PDFTool
from app.tools.adapters.python_tool import PythonTool
from app.tools.adapters.research_tool import ResearchTool
from app.tools.adapters.rest_api_tool import RESTAPITool
from app.tools.adapters.sql_tool import SQLTool
from app.sql_engine.tool import SQLEngineTool
from app.tools.manager import get_tool_manager
from app.tools.base import ToolPermissions
from app.platform.capabilities.models import PlanTier


# --------------------------------------------------------------------------- #
# Tool -> capabilities mapping
# --------------------------------------------------------------------------- #


_TOOL_CAPABILITIES: dict[type, list[str]] = {
    SQLTool: ["database", "sql_query", "read_data"],
    SQLEngineTool: ["database", "sql_query", "read_data", "analytics", "reporting", "business_intelligence"],
    PythonEngineTool: [
        "analytics",
        "data_cleaning",
        "profiling",
        "statistics",
        "correlation",
        "regression",
        "forecasting",
        "clustering",
        "anomaly_detection",
        "time_series",
        "hypothesis_testing",
        "feature_engineering",
        "recommendation",
    ],
    PythonTool: ["analytics", "python_analysis", "statistics", "computation"],
    ChartTool: ["visualization", "chart_generation", "plotting"],
    PDFTool: ["reporting", "pdf_generation", "report_generation"],
    ExcelTool: ["reporting", "excel_generation", "spreadsheet"],
    CSVTool: ["files", "csv_processing", "file_parsing"],
    RESTAPITool: ["external_api", "rest_call", "http_request"],
    ResearchTool: ["research", "web_research", "search"],
    EmailTool: ["communication", "email_send", "notification"],
    MemoryTool: ["memory", "memory_store", "memory_retrieve"],
}


# Platform & Licensing Layer - Tool permissions with capabilities and plans
_TOOL_PLATFORM_CONFIG: dict[type, dict] = {
    # Core tools - Starter
    SQLTool: {
        "required_capabilities": ["sql_engine"],
        "minimum_plan": PlanTier.STARTER.value,
    },
    SQLEngineTool: {
        "required_capabilities": ["sql_engine"],
        "minimum_plan": PlanTier.STARTER.value,
    },
    PythonTool: {
        "required_capabilities": [],
        "minimum_plan": PlanTier.STARTER.value,
    },
    ChartTool: {
        "required_capabilities": ["visualization_engine"],
        "minimum_plan": PlanTier.STARTER.value,
    },
    PDFTool: {
        "required_capabilities": ["reports"],
        "minimum_plan": PlanTier.STARTER.value,
    },
    ExcelTool: {
        "required_capabilities": ["reports"],
        "minimum_plan": PlanTier.STARTER.value,
    },
    CSVTool: {
        "required_capabilities": ["csv_upload"],
        "minimum_plan": PlanTier.STARTER.value,
    },

    # Professional tools
    PythonEngineTool: {
        "required_capabilities": ["python_engine"],
        "minimum_plan": PlanTier.PROFESSIONAL.value,
    },
    ResearchTool: {
        "required_capabilities": ["research_engine"],
        "minimum_plan": PlanTier.PROFESSIONAL.value,
    },
    MemoryTool: {
        "required_capabilities": ["rag"],
        "minimum_plan": PlanTier.PROFESSIONAL.value,
    },
    EmailTool: {
        "required_capabilities": ["notifications"],
        "minimum_plan": PlanTier.PROFESSIONAL.value,
    },
    RESTAPITool: {
        "required_capabilities": ["api_access"],
        "minimum_plan": PlanTier.PROFESSIONAL.value,
    },
}


def register_all_tools() -> None:
    """Instantiate and register every built-in placeholder tool.

    Idempotent — clears the registry first so re-runs are safe.
    """
    manager = get_tool_manager()

    # Each tool is instantiated fresh on every call so callers can mutate
    # class-level permissions without contaminating prior registrations.
    for tool_cls, caps in _TOOL_CAPABILITIES.items():
        tool = tool_cls()

        # Apply platform permissions if configured
        if tool_cls in _TOOL_PLATFORM_CONFIG:
            config = _TOOL_PLATFORM_CONFIG[tool_cls]
            tool.required_capabilities = config.get("required_capabilities", [])
            tool.minimum_plan = config.get("minimum_plan", PlanTier.STARTER.value)

            # Update permissions with plan
            tool.permissions = ToolPermissions(
                allowed_roles=tool.permissions.allowed_roles,
                denied_roles=tool.permissions.denied_roles,
                min_billing_tier=config.get("minimum_plan", "starter"),
                org_scope=tool.permissions.org_scope,
                required_capabilities=config.get("required_capabilities", []),
                minimum_plan=config.get("minimum_plan", PlanTier.STARTER.value),
            )

        manager.register_tool(tool, capabilities=caps, replace=True)


__all__ = ["register_all_tools"]