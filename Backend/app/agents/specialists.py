"""Specialized agents invoked by the Supervisor.

Each specialist is a small, self-contained class implementing
:func:`SpecializedAgent.run`. They share :class:`BaseAgent`:
  - a ``name`` (used by the Task Router to select them)
  - a ``description`` (used by the Supervisor/ModelRouter for planning prompts)
  - a single async ``run`` method that accepts the :class:`AgentState` plus
    a :class:`TaskTicket` and returns ``(outputs: dict, message: str)``

Production LLM calls go through the :class:`ModelRouter`. They are wrapped in
``run_llm`` so an integration import failure or a network failure ends in a
``LLMError`` that the Reflection / Error-Recovery nodes can react to.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from app.agents.model_router import model_router
from app.agents.state import AgentState, TaskTicket, TaskStatus
from app.core.exceptions import LLMError
from app.core.logging import get_logger

logger = get_logger(__name__)


@runtime_checkable
class SpecializedAgent(Protocol):
    """Contract every specialist satisfies."""

    name: str
    description: str

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        """Execute the task. Returns ``(structured outputs, assistant message)``."""
        ...


# --------------------------------------------------------------------------- #
# Helper shared by every specialist
# --------------------------------------------------------------------------- #


async def run_llm(state: AgentState, system_prompt: str, user_prompt: str) -> str:
    """Invoke the tenant's configured model with the given prompts.

    Returns the assistant text. Any failure is wrapped in :class:`LLMError`.
    """
    from uuid import UUID
    try:
        org_id = UUID(state["organization_id"])
    except (KeyError, ValueError) as exc:  # noqa: BLE001
        raise LLMError("organization_id missing from state") from exc

    model = await model_router.get_model(org_id)
    try:
        from langchain_core.messages import HumanMessage, SystemMessage  # noqa: PLC0415
        result = await model.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )
        return result.content if hasattr(result, "content") else str(result)
    except Exception as exc:  # noqa: BLE001
        logger.warning("agent.llm_failed", agent=state.get("selected_agent"),
                       error=str(exc))
        raise LLMError(str(exc)) from exc


# --------------------------------------------------------------------------- #
# Concrete specialists
# --------------------------------------------------------------------------- #


class SQLAgent:
    """Translates a natural-language data question into a read-only SQL query
    and returns results."""

    name = "sql_agent"
    description = (
        "Use when the user asks about data stored in their warehouse: querying, "
        "filtering, aggregations, joins. Returns rows as JSON."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        schema = task.inputs.get("schema", "(schema not provided)")
        prompt = (
            "You are the SQL Agent. Given the schema and the question, write "
            "a **read-only** SQL query. Only output the SQL.\n"
            f"Schema:\n{schema}\n\nQuestion:\n{task.description}"
        )
        sql = await run_llm(state, "You are a senior SQL engineer.", prompt)
        # Placeholder for execution — the tools layer will execute the SQL.
        return {"sql": sql}, f"SQLAgent: produced query ```sql\n{sql}\n```"


class PythonAnalysisAgent:
    """Generates and explains Python analysis code."""

    name = "python_analysis_agent"
    description = (
        "Use when the request needs numerical or statistical analysis "
        "(regressions, time-series, anomaly detection). Produces Python code."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = f"Write Python code that performs the following analysis:\n{task.description}"
        code = await run_llm(state, "You are a senior data scientist.", prompt)
        return {"code": code}, f"PythonAnalysisAgent: generated analysis code."


class BusinessAnalystAgent:
    """Interprets data outputs in business terms."""

    name = "business_analyst_agent"
    description = (
        "Use after data has been gathered to translate the findings into "
        "business implications (KPIs, risks, opportunities)."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are a Business Analyst. Interpret the following data findings "
            f"as clear business implications.\n\n{task.description}"
        )
        analysis = await run_llm(state, "You are a senior business analyst.", prompt)
        return {"analysis": analysis}, analysis


class VisualizationAgent:
    """Designs declarative chart specs."""

    name = "visualization_agent"
    description = (
        "Use when the user wants charts, dashboards, or visual summaries. "
        "Returns a declarative chart spec."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are the Visualization Agent. Produce a declarative chart spec "
            "(Vega-Lite JSON) for the following request.\n\n"
            f"{task.description}"
        )
        spec = await run_llm(state, "You are a senior BI engineer.", prompt)
        return {"chart_spec": spec}, "VisualizationAgent: produced chart spec."


class ReportAgent:
    """Assembles a structured report from collected findings."""

    name = "report_agent"
    description = "Use to produce a written multi-section report from findings."

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are the Report Agent. Produce a Markdown report with an "
            "executive summary, methodology, findings, and recommendations.\n\n"
            f"Inputs: {task.inputs}\n\nRequest: {task.description}"
        )
        report = await run_llm(state, "You are a senior technical writer.", prompt)
        return {"report": report}, report


class RecommendationAgent:
    """Proposes actions based on findings."""

    name = "recommendation_agent"
    description = "Use to produce prioritized, actionable recommendations."

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are the Recommendation Agent. Produce prioritized "
            "recommendations with rationale and expected impact.\n\n"
            f"{task.description}"
        )
        recs = await run_llm(state, "You are a senior advisor.", prompt)
        return {"recommendations": recs}, recs


class ResearchAgent:
    """Looks up external / contextual knowledge."""

    name = "research_agent"
    description = (
        "Use when the request requires context beyond the tenant data: market "
        "research, industry benchmarks, definitions."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are the Research Agent. Synthesize findings for the following "
            f"request and cite assumptions.\n\n{task.description}"
        )
        findings = await run_llm(state, "You are a senior researcher.", prompt)
        return {"research": findings}, findings


class ExecutiveStrategyAgent:
    """Synthesizes a strategic executive view across all specialist outputs."""

    name = "executive_strategy_agent"
    description = (
        "Use as a final step when an executive-level synthesis is required "
        "across findings, recommendations, and business implications."
    )

    async def run(
        self, state: AgentState, task: TaskTicket
    ) -> tuple[dict[str, Any], str]:
        prompt = (
            "You are the Executive Strategy Agent. Synthesize the following "
            "into a crisp executive view (objectives, key findings, decisions, "
            f"next steps).\n\n{task.description}"
        )
        synthesis = await run_llm(state, "You are a chief strategy officer.", prompt)
        return {"strategy": synthesis}, synthesis


# --------------------------------------------------------------------------- #
# Registry — used by the Task Router
# --------------------------------------------------------------------------- #


AGENTS: dict[str, SpecializedAgent] = {
    agent.name: agent
    for agent in (
        SQLAgent(),
        PythonAnalysisAgent(),
        BusinessAnalystAgent(),
        VisualizationAgent(),
        ReportAgent(),
        RecommendationAgent(),
        ResearchAgent(),
        ExecutiveStrategyAgent(),
    )
}


def list_specialists() -> list[dict[str, str]]:
    """Return metadata for every specialist, used by the Planner's prompt."""
    return [
        {"name": name, "description": agent.description}
        for name, agent in AGENTS.items()
    ]


async def dispatch(task: TaskTicket, state: AgentState) -> tuple[dict[str, Any], str]:
    """Invoke the agent named on ``task``."""
    agent = AGENTS.get(task.assigned_agent)
    if agent is None:
        raise LLMError(
            f"No specialized agent named '{task.assigned_agent}'",
            details={"available": list(AGENTS)},
        )
    task.status = TaskStatus.RUNNING
    try:
        outputs, message = await agent.run(state, task)
    except Exception as exc:  # noqa: BLE001
        task.status = TaskStatus.FAILED
        task.error = str(exc)
        raise
    task.outputs = outputs
    task.status = TaskStatus.DONE
    return outputs, message
