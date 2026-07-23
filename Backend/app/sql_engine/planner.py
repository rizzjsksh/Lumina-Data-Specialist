"""SQL Planner — converts natural language + schema + semantic catalog into a
structured :class:`QueryPlan` the generator can compile.

The planner uses the tenant's configured LLM (via :class:`ModelRouter`) to
map "show me top 5 customers by revenue this quarter" to::

    QueryPlan(
        base_table="customers",
        joins=[JoinSpec(table="orders", alias="o", on="c.id = o.customer_id")],
        selects=["c.name", "SUM(o.amount) AS revenue"],
        aggregations=[AggregationSpec("SUM", "o.amount", alias="revenue")],
        order_by=[("revenue", "DESC")],
        limit=5,
    )

The LLM output is parsed defensively — any unparseable field falls back to a
safe default so the pipeline never crashes on a malformed model response.
"""

from __future__ import annotations

import json
from uuid import UUID

from app.agents.model_router import model_router
from app.core.exceptions import LLMError
from app.core.logging import get_logger
from app.sql_engine.schema_discovery import SchemaDiscovery
from app.sql_engine.semantic_catalog import get_semantic_catalog
from app.sql_engine.types import (
    AggregationSpec,
    FilterSpec,
    JoinSpec,
    JoinType,
    QueryPlan,
    SchemaInfo,
    WindowSpec,
)

logger = get_logger(__name__)


class SQLPlanner:
    """Translates NL -> :class:`QueryPlan` using the tenant LLM + schema + catalog."""

    def __init__(self, schema_discovery: SchemaDiscovery) -> None:
        self._discovery = schema_discovery

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def plan(
        self,
        *,
        natural_language: str,
        database_id: str,
        organization_id: UUID,
        semantic_context: dict[str, Any] | None = None,
    ) -> "QueryPlan":
        """Return a :class:`QueryPlan` for ``natural_language``."""
        schema = await self._discovery.get_schema(database_id)
        catalog = get_semantic_catalog().get(organization_id)

        schema_summary = _summarise_schema(schema)
        catalog_summary = _summarise_catalog(catalog)
        prompt = _build_planner_prompt(
            natural_language, schema_summary, catalog_summary, semantic_context
        )

        raw = await _call_llm(organization_id, prompt)

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("planner.unparseable", raw=raw[:500])
            parsed = {"intent": "fallback", "base_table": schema.tables[0].name if schema.tables else "unknown"}

        return _to_query_plan(parsed, schema)


# --------------------------------------------------------------------------- #
# Prompt + parsing helpers
# --------------------------------------------------------------------------- #


def _summarise_schema(schema: "SchemaInfo") -> str:
    """Return a compact text summary of the schema for the planner prompt."""
    lines: list[str] = []
    for t in schema.tables[:100]:  # cap to keep prompt bounded
        cols = ", ".join(f"{c.name}({c.data_type})" for c in t.columns[:30])
        lines.append(f"- {t.qualified_name}: {cols}")
    return "\n".join(lines)


def _summarise_catalog(catalog) -> str:
    if not catalog:
        return "(no semantic catalog)"
    parts = []
    if catalog.kpis:
        parts.append("KPIs: " + ", ".join(f"{k} ({v.formula})" for k, v in catalog.kpis.items()))
    if catalog.metrics:
        parts.append("Metrics: " + ", ".join(f"{k}: {v.expression}" for k, v in catalog.metrics.items()))
    if catalog.dimensions:
        parts.append("Dimensions: " + ", ".join(f"{k}: {v.column}" for k, v in catalog.dimensions.items()))
    if catalog.table_aliases:
        parts.append("Table aliases: " + ", ".join(f"{k}->{v}" for k, v in catalog.table_aliases.items()))
    return "\n".join(parts) if parts else "(empty catalog)"


def _build_planner_prompt(nl: str, schema_summary: str, catalog_summary: str, ctx: dict[str, Any] | None) -> str:
    ctx_str = json.dumps(ctx) if ctx else "{}"
    return (
        "You are the SQL Planner. Given the user's question, the database schema, "
        "and the organisation's semantic catalog, return a JSON object with the "
        "following keys:\n"
        '  "intent": short label for the user intent,\n'
        '  "base_table": fully qualified table name,\n'
        '  "base_alias": short alias (e.g. "t"),\n'
        '  "selects": list of "table.col" or "table.col AS x" strings,\n'
        '  "joins": list of {"table","alias","join_type","on"},\n'
        '  "filters": list of {"column","operator","value"},\n'
        '  "aggregations": list of {"function","column","alias"},\n'
        '  "windows": list of {"function","column","partition_by":[],"order_by":[],"alias"},\n'
        '  "group_by": list of column references,\n'
        '  "having": list of {"column","operator","value"},\n'
        '  "order_by": list of [column, "ASC"|"DESC"],\n'
        '  "limit": int or null,\n'
        '  "offset": int or null,\n'
        '  "ctes": list of {"name","columns":[]},\n'
        '  "distinct": bool.\n\n'
        f"Schema:\n{schema_summary}\n\n"
        f"Semantic Catalog:\n{catalog_summary}\n\n"
        f"Semantic Context:\n{ctx_str}\n\n"
        f"User question:\n{nl}\n\n"
        "Return ONLY valid JSON — no markdown fences, no commentary."
    )


async def _call_llm(organization_id: "UUID", prompt: str) -> str:
    from langchain_core.messages import HumanMessage, SystemMessage  # noqa: PLC0415

    model = await model_router.get_model(organization_id)
    try:
        system = SystemMessage(content="You are a senior SQL planner. Output JSON only.")
        user = HumanMessage(content=prompt)
        result = await model.ainvoke([system, user])
        return result.content if hasattr(result, "content") else str(result)
    except Exception as exc:  # noqa: BLE001
        raise LLMError(f"Planner LLM call failed: {exc}") from exc


def _to_query_plan(parsed: dict[str, Any], schema: "SchemaInfo") -> "QueryPlan":
    """Coerce parsed JSON into a :class:`QueryPlan` with safe defaults."""
    from app.sql_engine.types import (
        AggregationSpec,
        FilterSpec,
        JoinSpec,
        JoinType,
        QueryPlan,
        WindowSpec,
    )

    base_table = parsed.get("base_table") or (
        schema.tables[0].qualified_name if schema.tables else "unknown"
    )
    base_alias = parsed.get("base_alias", "t")
    joins = [_parse_join(j) for j in parsed.get("joins", [])]
    filters = [_parse_filter(f) for f in parsed.get("filters", [])]
    aggs = [_parse_agg(a) for a in parsed.get("aggregations", [])]
    windows = [_parse_window(w) for w in parsed.get("windows", [])]
    having = [_parse_filter(f) for f in parsed.get("having", [])]
    order_by = [
        (t[0], t[1].upper() if isinstance(t[1], str) and len(t[1]) >= 3 else "ASC")
        for t in parsed.get("order_by", [])
        if isinstance(t, list) and len(t) == 2
    ]
    return QueryPlan(
        intent=parsed.get("intent", "unknown"),
        base_table=base_table,
        base_alias=base_alias,
        selects=parsed.get("selects", []),
        joins=joins,
        filters=filters,
        aggregations=aggs,
        windows=windows,
        group_by=parsed.get("group_by", []),
        having=having,
        order_by=order_by,
        limit=parsed.get("limit"),
        offset=parsed.get("offset"),
        ctes=parsed.get("ctes", []),
        distinct=bool(parsed.get("distinct", False)),
    )


def _parse_join(j: dict[str, Any]) -> "JoinSpec":
    from app.sql_engine.types import JoinSpec, JoinType
    try:
        jt = JoinType(j.get("join_type", "INNER").upper())
    except ValueError:
        jt = JoinType.INNER
    return JoinSpec(
        table=j.get("table", ""),
        alias=j.get("alias", ""),
        join_type=jt,
        on=j.get("on"),
    )


def _parse_filter(f: dict[str, Any]) -> "FilterSpec":
    from app.sql_engine.types import FilterSpec
    return FilterSpec(
        column=f.get("column", ""),
        operator=f.get("operator", "="),
        value=f.get("value"),
    )


def _parse_agg(a: dict[str, Any]) -> "AggregationSpec":
    from app.sql_engine.types import AggregationSpec
    return AggregationSpec(
        function=a.get("function", "COUNT").upper(),
        column=a.get("column", "*"),
        alias=a.get("alias"),
    )


def _parse_window(w: dict[str, Any]) -> "WindowSpec":
    from app.sql_engine.types import WindowSpec
    return WindowSpec(
        function=w.get("function", "ROW_NUMBER").upper(),
        column=w.get("column", "*"),
        partition_by=w.get("partition_by", []),
        order_by=w.get("order_by", []),
        alias=w.get("alias"),
    )