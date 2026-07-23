"""SQL Generator — compiles a :class:`QueryPlan` into a SQL string.

Supports:
* CTEs
* JOINs (INNER / LEFT / RIGHT / FULL)
* WHERE filters with parameterised values (inline for the executor)
* GROUP BY + HAVING
* Aggregations (SUM, COUNT, AVG, MIN, MAX)
* Window functions (ROW_NUMBER, RANK, SUM, AVG, …) with PARTITION BY / ORDER BY
* ORDER BY + LIMIT / OFFSET
* DISTINCT
"""

from __future__ import annotations

from app.sql_engine.types import (
    AggregationSpec,
    FilterSpec,
    JoinSpec,
    JoinType,
    QueryPlan,
    WindowSpec,
)

logger = None  # lazy


class SQLGenerator:
    """Render a :class:`QueryPlan` as a single SQL string."""

    def generate(self, plan: "QueryPlan") -> str:
        """Compile ``plan`` to a single SQL string."""
        global logger
        if logger is None:
            from app.core.logging import get_logger
            logger = get_logger(__name__)

        parts: list[str] = []

        # ---- CTEs ----
        if plan.ctes:
            cte_parts = []
            for cte in plan.ctes:
                name = cte.get("name", "cte")
                cols = cte.get("columns", [])
                cols_sql = f"({', '.join(cols)})" if cols else ""
                body = cte.get("sql", "SELECT 1")
                cte_parts.append(f"{name}{cols_sql} AS (\n{body}\n)")
            parts.append("WITH " + ",\n".join(cte_parts) + "\n")

        # ---- SELECT ----
        select_kw = "SELECT DISTINCT" if plan.distinct else "SELECT"
        select_items = list(plan.selects)

        for agg in plan.aggregations:
            select_items.append(_render_agg(agg))

        for win in plan.windows:
            select_items.append(_render_window(win))

        select_clause = ", ".join(select_items) if select_items else "*"
        parts.append(f"{select_kw} {select_clause}")

        # ---- FROM ----
        parts.append(f"FROM {plan.base_table} AS {plan.base_alias}")

        # ---- JOINs ----
        for join in plan.joins:
            parts.append(_render_join(join))

        # ---- WHERE ----
        if plan.filters:
            where = " AND ".join(_render_filter(f) for f in plan.filters)
            parts.append(f"WHERE {where}")

        # ---- GROUP BY ----
        if plan.group_by:
            parts.append("GROUP BY " + ", ".join(plan.group_by))

        # ---- HAVING ----
        if plan.having:
            having = " AND ".join(_render_filter(f) for f in plan.having)
            parts.append(f"HAVING {having}")

        # ---- ORDER BY ----
        if plan.order_by:
            order = ", ".join(f"{col} {direction}" for col, direction in plan.order_by)
            parts.append(f"ORDER BY {order}")

        # ---- LIMIT / OFFSET ----
        if plan.limit is not None:
            parts.append(f"LIMIT {int(plan.limit)}")
        if plan.offset is not None:
            parts.append(f"OFFSET {int(plan.offset)}")

        return "\n".join(parts) + ";"


# --------------------------------------------------------------------------- #
# Renderers
# --------------------------------------------------------------------------- #


def _render_join(join: "JoinSpec") -> str:
    on = f"ON {join.on}" if join.on else ""
    alias = f"AS {join.alias}" if join.alias else ""
    return f"{join.join_type.value} JOIN {join.table} {alias} {on}".strip()


def _render_filter(f: "FilterSpec") -> str:
    val = _literal(f.value)
    op = f.operator.upper()
    if op in ("IN", "NOT IN") and isinstance(f.value, (list, tuple)):
        items = ", ".join(_literal(v) for v in f.value)
        return f"{f.column} {op} ({items})"
    if op in ("IS NULL", "IS NOT NULL"):
        return f"{f.column} {op}"
    if op == "BETWEEN" and isinstance(f.value, (list, tuple)) and len(f.value) == 2:
        return f"{f.column} BETWEEN {_literal(f.value[0])} AND {_literal(f.value[1])}"
    return f"{f.column} {op} {val}"


def _render_agg(agg: "AggregationSpec") -> str:
    expr = f"{agg.function}({agg.column})"
    if agg.alias:
        return f"{expr} AS {agg.alias}"
    return expr


def _render_window(win: "WindowSpec") -> str:
    parts: list[str] = []
    if win.partition_by:
        parts.append("PARTITION BY " + ", ".join(win.partition_by))
    if win.order_by:
        parts.append("ORDER BY " + ", ".join(win.order_by))
    over = " ".join(parts)
    expr = f"{win.function}({win.column}) OVER ({over})"
    if win.alias:
        return f"{expr} AS {win.alias}"
    return expr


def _literal(value: Any) -> str:
    """Render a Python scalar as a SQL literal (naive escaper)."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    safe = str(value).replace("'", "''")
    return f"'{safe}'"