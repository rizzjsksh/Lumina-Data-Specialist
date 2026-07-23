"""SQL Optimizer — estimates a query's complexity score and suggests indexes.

No rewrite rules are applied yet (the LLM-generated SQL is expected to already
be reasonable). The optimizer focuses on:

* **Complexity score** (1..10) — based on count of joins, aggregations,
  window functions, subqueries, and whether ``SELECT *`` is present.
* **Full-scan heuristic** — flags queries that lack a WHERE on a likely large
  table.
* **Index recommendations** — for each WHERE / JOIN ON column, suggest
  ``CREATE INDEX`` if it's not already a primary key.

The output is an :class:`~app.sql_engine.types.OptimizationResult` that includes
the original SQL unchanged + the complexity estimate so the supervisor and UI
can surface it.
"""

from __future__ import annotations

import re

from app.sql_engine.types import (
    ComplexityEstimate,
    OptimizationResult,
    QueryPlan,
    SchemaInfo,
)

# Heuristic caps — used to normalise counts into the 1..10 score range.
_JOIN_WEIGHT = 2
_AGG_WEIGHT = 1
_WINDOW_WEIGHT = 2
_FILTER_WEIGHT = 0.5
_CTE_WEIGHT = 1


class SQLOptimizer:
    """Static complexity estimator."""

    def estimate(self, plan: QueryPlan, schema: SchemaInfo | None = None) -> ComplexityEstimate:
        """Return a :class:`ComplexityEstimate` for ``plan``."""
        score = 1
        notes: list[str] = []
        suggested_indexes: list[str] = []

        # Joins
        if plan.joins:
            score += len(plan.joins) * _JOIN_WEIGHT
            notes.append(f"{len(plan.joins)} join(s)")
            for j in plan.joins:
                if j.on:
                    parts = re.findall(r"(\w+)\.(\w+)", j.on)
                    for _tbl, col in parts:
                        suggested_indexes.append(
                            f"CREATE INDEX IF NOT EXISTS ix_{j.alias}_{col} ON {j.table}({col});"
                        )

        # Aggregations
        if plan.aggregations:
            score += len(plan.aggregations) * _AGG_WEIGHT
            notes.append(f"{len(plan.aggregations)} aggregation(s)")

        # Window functions
        if plan.windows:
            score += len(plan.windows) * _WINDOW_WEIGHT
            notes.append(f"{len(plan.windows)} window function(s)")

        # Filters
        full_scan_likely = False
        if not plan.filters and not plan.aggregations:
            full_scan_likely = True
            notes.append("No WHERE / aggregation — full scan likely.")
            score += 2

        if plan.filters:
            score += int(len(plan.filters) * _FILTER_WEIGHT)
            base_table = schema.find_table(plan.base_table) if schema else None
            for f in plan.filters:
                if base_table and _column_in_table(base_table, f.column.split(".")[-1]):
                    if not _is_pk(base_table, f.column.split(".")[-1]):
                        suggested_indexes.append(
                            f"CREATE INDEX IF NOT EXISTS ix_{base_table.name}_{f.column} "
                            f"ON {base_table.qualified_name}({f.column});"
                        )

        # CTEs
        if plan.ctes:
            score += len(plan.ctes) * _CTE_WEIGHT
            notes.append(f"{len(plan.ctes)} CTE(s)")

        # Limit guard
        if plan.limit is None:
            notes.append("No LIMIT — consider capping results.")
        else:
            score += 1 if plan.limit > 10_000 else 0

        score = max(1, min(10, score))
        return ComplexityEstimate(
            score=score,
            full_scan_likely=full_scan_likely,
            suggested_indexes=list(set(suggested_indexes)),
            notes=notes,
        )

    def optimize(self, plan: QueryPlan, sql: str, schema: SchemaInfo | None = None) -> OptimizationResult:
        """Return an :class:`OptimizationResult` wrapping the estimate.

        No SQL rewrite is performed — the original is returned unchanged.
        """
        complexity = self.estimate(plan, schema)
        return OptimizationResult(
            optimized_sql=sql,
            complexity=complexity,
            rewritten=False,
            changes=[],
        )


def _column_in_table(table, column_name: str) -> bool:
    return any(c.name.lower() == column_name.lower() for c in table.columns)


def _is_pk(table, column_name: str) -> bool:
    return any(c.is_primary_key and c.name.lower() == column_name.lower() for c in table.columns)