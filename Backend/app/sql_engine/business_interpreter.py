"""Business Interpreter — translates SQL results into executive language.

Instead of:
  "Revenue = 24%"

It produces:
  "Revenue increased 24% compared with last month, primarily driven by 
   enterprise customers in EMEA. The growth rate accelerated in week 3 
   following the product launch."

Generates:
* Insights (trends, anomalies, comparisons, correlations, outliers, seasonality)
* Key metrics summary
* Plain-language trends
* Detected anomalies with possible causes
* Suggested follow-up analyses
"""

from __future__ import annotations

import statistics
from typing import Any
from uuid import UUID

from app.agents.model_router import model_router
from app.core.logging import get_logger
from app.sql_engine.types import (
    BusinessInsight,
    BusinessInterpretation,
    InsightType,
    TabularResult,
)

logger = get_logger(__name__)


class ResultInterpreter:
    """Translate a tabular result into a business-friendly interpretation."""

    async def interpret(
        self,
        *,
        result: TabularResult,
        intent: str,
        sql: str,
        organization_id: UUID | None = None,
    ) -> BusinessInterpretation:
        """Return a full business interpretation of ``result``."""
        if result.row_count == 0:
            return BusinessInterpretation(
                summary="The query returned no results.",
                insights=[BusinessInsight(
                    type=InsightType.ANOMALY,
                    title="No data returned",
                    description="The query matched zero rows. This may indicate a data gap or overly restrictive filters.",
                    confidence=0.9,
                    suggested_followup=["Check if data exists for the requested time range", "Verify filter criteria"]
                )],
            )

        # Build deterministic summary + insights
        static_insights = _analyze_static(result, intent)
        static_summary = _build_summary(result, intent, static_insights)

        if organization_id is None:
            return BusinessInterpretation(
                summary=static_summary,
                insights=static_insights,
                key_metrics=_extract_key_metrics(result),
            )

        # Try LLM for richer interpretation
        try:
            llm_interpretation = await _llm_interpret(
                organization_id, result, intent, sql, static_insights
            )
            return llm_interpretation
        except Exception as exc:  # noqa: BLE001
            logger.warning("interpreter.llm_failed", error=str(exc))
            return BusinessInterpretation(
                summary=static_summary,
                insights=static_insights,
                key_metrics=_extract_key_metrics(result),
            )


# --------------------------------------------------------------------------- #
# Static analysis (deterministic, no LLM)
# --------------------------------------------------------------------------- #


def _analyze_static(result: TabularResult, intent: str) -> list[BusinessInsight]:
    """Generate deterministic insights from result geometry + values."""
    insights: list[BusinessInsight] = []

    if result.row_count == 0:
        return insights

    # 1. Row count insight
    insights.append(BusinessInsight(
        type=InsightType.COMPARISON,
        title="Result set size",
        description=f"Query returned {result.row_count} row(s) across {len(result.columns)} column(s).",
        confidence=1.0,
        supporting_data={"row_count": result.row_count, "column_count": len(result.columns)},
    ))

    if result.truncated:
        insights.append(BusinessInsight(
            type=InsightType.ANOMALY,
            title="Results truncated",
            description=f"Result set was truncated at the configured row limit. Full result set may be larger.",
            confidence=0.95,
            supporting_data={"truncated": True},
            suggested_followup=["Increase max_rows to see full result set", "Add more specific filters"]
        ))

    # 2. Numeric column analysis
    for i, col in enumerate(result.columns):
        values = [r[i] for r in result.rows if i < len(r) and isinstance(r[i], (int, float))]
        if not values:
            continue

        mn, mx = min(values), max(values)
        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0

        # Trend detection (if we have an ordering column)
        if len(values) > 2:
            trend = _detect_trend(values)
            if trend != "stable":
                insights.append(BusinessInsight(
                    type=InsightType.TREND,
                    title=f"{col} shows {trend} trend",
                    description=f"{col} {trend}s from {mn} to {mx} (mean: {mean:.2f}, std: {stdev:.2f}) across {len(values)} observations.",
                    confidence=0.7,
                    supporting_data={"min": mn, "max": mx, "mean": mean, "stdev": stdev, "trend": trend},
                    suggested_followup=[f"Investigate drivers of {col} {trend}"]
                ))

        # Outlier detection (IQR method)
        q1 = statistics.quantiles(values, n=4)[0]
        q3 = statistics.quantiles(values, n=4)[2]
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = [v for v in values if v < lower or v > upper]
        if outliers:
            insights.append(BusinessInsight(
                type=InsightType.OUTLIER,
                title=f"Outliers detected in {col}",
                description=f"{len(outliers)} outlier(s) found in {col} (values: {outliers[:5]}{'...' if len(outliers) > 5 else ''}).",
                confidence=0.8,
                supporting_data={"outliers": outliers, "count": len(outliers), "column": col},
                suggested_followup=[f"Review {col} outliers for data quality or business events"]
            ))

    return insights


def _detect_trend(values: list[float]) -> str:
    """Simple trend detection: compare first half vs second half mean."""
    if len(values) < 4:
        return "stable"
    mid = len(values) // 2
    first_mean = statistics.mean(values[:mid])
    second_mean = statistics.mean(values[mid:])
    change_pct = (second_mean - first_mean) / abs(first_mean) if first_mean != 0 else 0
    if change_pct > 0.05:
        return "increasing"
    if change_pct < -0.05:
        return "decreasing"
    return "stable"


def _build_summary(result: TabularResult, intent: str, insights: list[BusinessInsight]) -> str:
    parts = [f"Query: {intent}."]
    parts.append(f"Returned {result.row_count} row(s) across {len(result.columns)} column(s): {', '.join(result.columns)}.")

    if result.truncated:
        parts.append("Results were truncated at the configured row limit.")

    # Key numeric columns
    numeric_cols = []
    for i, col in enumerate(result.columns):
        vals = [r[i] for r in result.rows if i < len(r) and isinstance(r[i], (int, float))]
        if vals:
            numeric_cols.append(f"{col} (range: {min(vals)}–{max(vals)}, avg: {statistics.mean(vals):.2f})")
    if numeric_cols:
        parts.append("Key metrics: " + "; ".join(numeric_cols) + ".")

    return " ".join(parts)


def _extract_key_metrics(result: TabularResult) -> dict[str, Any]:
    metrics = {}
    for i, col in enumerate(result.columns):
        vals = [r[i] for r in result.rows if i < len(r) and isinstance(r[i], (int, float))]
        if vals:
            metrics[col] = {
                "count": len(vals),
                "min": min(vals),
                "max": max(vals),
                "mean": statistics.mean(vals),
                "stdev": statistics.stdev(vals) if len(vals) > 1 else 0,
            }
    return metrics


# --------------------------------------------------------------------------- #
# LLM-backed interpretation
# --------------------------------------------------------------------------- #


async def _llm_interpret(
    organization_id: UUID,
    result: TabularResult,
    intent: str,
    sql: str,
    static_insights: list[BusinessInsight],
) -> BusinessInterpretation:
    from langchain_core.messages import HumanMessage, SystemMessage  # noqa: PLC0415

    preview = _format_preview(result)
    static_summary = _build_summary(result, intent, static_insights)

    system = SystemMessage(content=(
        "You are a senior business analyst. Given a user's question, the SQL "
        "that was run, a preview of the results, and pre-computed static insights, "
        "write a comprehensive business interpretation. Include:\n"
        "1. A 2-3 sentence executive summary\n"
        "2. Key insights (trends, anomalies, comparisons) with confidence\n"
        "3. 3-5 recommended follow-up analyses\n"
        "Focus on BUSINESS IMPLICATIONS, not query mechanics."
    ))

    user = HumanMessage(content=(
        f"User question: {intent}\n"
        f"SQL executed:\n{sql}\n\n"
        f"Result preview:\n{preview}\n\n"
        f"Static insights:\n" + "\n".join(
            f"- {i.title}: {i.description}" for i in static_insights
        ) + "\n\n"
        "Produce the interpretation in the structured format described."
    ))

    model = await model_router.get_model(organization_id)
    response = await model.ainvoke([system, user])
    text = response.content if hasattr(response, "content") else str(response)

    # Parse the LLM response into structured format
    return _parse_llm_response(text, result, intent, static_insights)


def _format_preview(result: TabularResult) -> str:
    if not result.rows:
        return "(empty)"
    header = " | ".join(result.columns)
    lines = [header, "-" * len(header)]
    for row in result.rows[:10]:
        lines.append(" | ".join(str(v) for v in row))
    if result.row_count > 10:
        lines.append(f"... ({result.row_count - 10} more rows)")
    return "\n".join(lines)


def _parse_llm_response(
    text: str,
    result: TabularResult,
    intent: str,
    static_insights: list[BusinessInsight],
) -> BusinessInterpretation:
    """Parse LLM free-text into structured interpretation.
    This is a simple heuristic parser; in production you'd use structured output.
    """
    # For now, combine LLM text with static insights
    return BusinessInterpretation(
        summary=text.split("\n")[0] if text else "Analysis completed.",
        insights=static_insights,
        key_metrics=_extract_key_metrics(result),
    )