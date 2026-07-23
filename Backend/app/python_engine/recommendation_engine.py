"""Recommendation Engine Module.

Generates business recommendations based on analysis results:
- Business opportunities
- Risks
- Suggested actions
- Executive recommendations
"""

from __future__ import annotations

from typing import Any

import numpy as np

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    Recommendation,
    RecommendationCategory,
    RecommendationPriority,
    RecommendationSet,
)


class RecommendationEngine:
    """Generates business recommendations from analysis results."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def generate(
        self,
        analysis_results: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> RecommendationSet:
        """Generate recommendations based on all analysis results."""
        ctx = context or {}
        recommendations: list[Recommendation] = []

        # 1. Data Quality Recommendations
        if "profiling" in analysis_results:
            recommendations.extend(self._from_profiling(analysis_results["profiling"]))

        # 2. Anomaly Recommendations
        if "anomaly_detection" in analysis_results:
            recommendations.extend(self._from_anomalies(analysis_results["anomaly_detection"]))

        # 3. Correlation/Regression Recommendations
        if "correlation" in analysis_results:
            recommendations.extend(self._from_correlation(analysis_results["correlation"]))

        if "regression" in analysis_results:
            recommendations.extend(self._from_regression(analysis_results["regression"]))

        # 4. Forecasting Recommendations
        if "forecasting" in analysis_results:
            recommendations.extend(self._from_forecasting(analysis_results["forecasting"]))

        # 5. Clustering Recommendations
        if "clustering" in analysis_results:
            recommendations.extend(self._from_clustering(analysis_results["clustering"]))

        # 6. Time Series Recommendations
        if "time_series" in analysis_results:
            recommendations.extend(self._from_time_series(analysis_results["time_series"]))

        # 7. Business Context Recommendations
        if ctx.get("business_goals"):
            recommendations.extend(self._from_business_context(ctx["business_goals"]))

        # Categorize and prioritize
        quick_wins = [r for r in recommendations if r.priority == RecommendationPriority.HIGH and r.effort_estimate == "low"]
        strategic = [r for r in recommendations if r.category == RecommendationCategory.OPPORTUNITY and r.priority in (RecommendationPriority.HIGH, RecommendationPriority.CRITICAL)]
        risks = [r for r in recommendations if r.category == RecommendationCategory.RISK]

        # Executive summary
        exec_summary = self._generate_executive_summary(recommendations, ctx)

        return RecommendationSet(
            recommendations=recommendations,
            executive_summary=exec_summary,
            total_opportunities=len([r for r in recommendations if r.category == RecommendationCategory.OPPORTUNITY]),
            total_risks=len(risks),
            quick_wins=quick_wins,
            strategic_initiatives=strategic,
        )

    # ------------------------------------------------------------------ #
    # Source-Specific Recommendations
    # ------------------------------------------------------------------ #

    def _from_profiling(self, profiling: dict[str, Any]) -> list[Recommendation]:
        recs = []
        quality_score = profiling.get("quality_score", 100)
        issues = profiling.get("issues", [])

        if quality_score < 70:
            recs.append(Recommendation(
                title="Improve Data Quality",
                description=f"Data quality score is {quality_score:.1f}/100. Multiple issues detected.",
                category=RecommendationCategory.RISK,
                priority=RecommendationPriority.HIGH if quality_score < 50 else RecommendationPriority.MEDIUM,
                confidence=0.9,
                supporting_data={"quality_score": quality_score, "issue_count": len(issues)},
                suggested_actions=[
                    "Implement data validation at ingestion",
                    "Set up automated data quality monitoring",
                    "Create data quality dashboards for stakeholders",
                ],
                effort_estimate="medium",
            ))

        for issue in issues:
            if issue.get("type") == "high_nulls":
                recs.append(Recommendation(
                    title=f"Handle Missing Data in {issue['column']}",
                    description=f"Column has {issue.get('null_pct', 0):.1f}% missing values.",
                    category=RecommendationCategory.OPTIMIZATION,
                    priority=RecommendationPriority.MEDIUM,
                    confidence=0.85,
                    supporting_data={"column": issue["column"], "null_pct": issue.get("null_pct")},
                    suggested_actions=[
                        f"Investigate why {issue['column']} has missing values",
                        "Implement imputation strategy",
                        "Add validation at source",
                    ],
                    effort_estimate="low",
                ))

        return recs

    def _from_anomalies(self, anomalies: dict[str, Any]) -> list[Recommendation]:
        recs = []
        n_anomalies = anomalies.get("n_anomalies", 0)
        pct = anomalies.get("anomaly_pct", 0)
        affected = anomalies.get("affected_columns", [])

        if pct > 5:
            recs.append(Recommendation(
                title="Investigate High Anomaly Rate",
                description=f"{pct:.1f}% of records flagged as anomalous. Potential data quality or fraud issue.",
                category=RecommendationCategory.INVESTIGATION,
                priority=RecommendationPriority.CRITICAL if pct > 10 else RecommendationPriority.HIGH,
                confidence=0.9,
                supporting_data={"anomaly_count": n_anomalies, "rate": pct, "affected_columns": affected},
                suggested_actions=[
                    "Review flagged records for data entry errors",
                    "Check for fraudulent transactions",
                    "Validate data pipeline integrity",
                    "Implement anomaly alerts in production",
                ],
                effort_estimate="medium",
            ))

        return recs

    def _from_correlation(self, correlation: dict[str, Any]) -> list[Recommendation]:
        recs = []
        strong = correlation.get("strong_pairs", [])
        moderate = correlation.get("moderate_pairs", [])

        if strong:
            recs.append(Recommendation(
                title="Leverage Strong Correlations",
                description=f"Found {len(strong)} strong correlation pairs (|r| >= 0.7).",
                category=RecommendationCategory.OPPORTUNITY,
                priority=RecommendationPriority.MEDIUM,
                confidence=0.8,
                supporting_data={"strong_pairs": strong},
                suggested_actions=[
                    "Use highly correlated features for feature engineering",
                    "Build predictive models using correlated features",
                    "Monitor for multicollinearity in models",
                ],
                effort_estimate="low",
            ))

        return recs

    def _from_regression(self, regression: dict[str, Any]) -> list[Recommendation]:
        recs = []
        r2 = regression.get("r_squared", 0)
        features = regression.get("feature_importance", {})

        if r2 > 0.5 and features:
            top_feature = max(features, key=features.get)
            recs.append(Recommendation(
                title=f"Optimize {top_feature} to Drive {regression.get('target', 'Target')}",
                description=f"Regression model (R²={r2:.2f}) identifies {top_feature} as top driver.",
                category=RecommendationCategory.OPPORTUNITY,
                priority=RecommendationPriority.HIGH,
                confidence=min(0.9, r2),
                supporting_data={"top_feature": top_feature, "importance": features[top_feature], "r2": r2},
                suggested_actions=[
                    f"Design experiments to increase {top_feature}",
                    "A/B test interventions targeting this driver",
                    "Monitor impact on target metric",
                ],
                effort_estimate="medium",
            ))

        return recs

    def _from_forecasting(self, forecasting: dict[str, Any]) -> list[Recommendation]:
        recs = []
        trend = forecasting.get("trend", "stable")
        metrics = forecasting.get("metrics", {})

        if trend == "decreasing":
            recs.append(Recommendation(
                title="Address Declining Trend",
                description=f"Forecast shows declining trend for {forecasting.get('target_column', 'metric')}.",
                category=RecommendationCategory.RISK,
                priority=RecommendationPriority.HIGH,
                confidence=0.8,
                supporting_data={"trend": trend, "metrics": metrics},
                suggested_actions=[
                    "Identify root causes of decline",
                    "Launch retention/engagement campaigns",
                    "Review pricing and competitive positioning",
                ],
                effort_estimate="high",
            ))

        if metrics.get("mape", 100) > 20:
            recs.append(Recommendation(
                title="Improve Forecast Accuracy",
                description=f"Current MAPE of {metrics['mape']:.1f}% exceeds 20% threshold.",
                category=RecommendationCategory.OPTIMIZATION,
                priority=RecommendationPriority.MEDIUM,
                confidence=0.7,
                supporting_data={"mape": metrics["mape"]},
                suggested_actions=[
                    "Add more exogenous variables",
                    "Try ensemble forecasting methods",
                    "Increase training data window",
                ],
                effort_estimate="medium",
            ))

        return recs

    def _from_clustering(self, clustering: dict[str, Any]) -> list[Recommendation]:
        recs = []
        segments = clustering.get("business_segments", [])

        if segments:
            recs.append(Recommendation(
                title="Personalize Strategies by Customer Segment",
                description=f"Identified {len(segments)} distinct customer segments with different characteristics.",
                category=RecommendationCategory.OPPORTUNITY,
                priority=RecommendationPriority.HIGH,
                confidence=0.85,
                supporting_data={"segments": segments},
                suggested_actions=[
                    "Develop segment-specific marketing campaigns",
                    "Tailor product recommendations per segment",
                    "Optimize pricing by segment willingness-to-pay",
                    "Design segment-specific retention programs",
                ],
                effort_estimate="high",
            ))

        return recs

    def _from_time_series(self, ts: dict[str, Any]) -> list[Recommendation]:
        recs = []
        comparisons = ts.get("period_comparisons", [])

        for comp in comparisons:
            if comp.pct_change < -10:
                recs.append(Recommendation(
                    title=f"Address {abs(comp.pct_change):.1f}% Decline in {comp.metric}",
                    description=f"{comp.metric} declined {abs(comp.pct_change):.1f}% {comp.period_b_name} vs {comp.period_a_name}.",
                    category=RecommendationCategory.RISK,
                    priority=RecommendationPriority.HIGH,
                    confidence=0.85,
                    supporting_data=comp.__dict__,
                    suggested_actions=[
                        f"Investigate drivers of {comp.metric} decline",
                        "Compare with competitor benchmarks",
                        "Launch recovery campaign",
                    ],
                    effort_estimate="medium",
                ))

        return recs

    def _from_business_context(self, goals: list[str]) -> list[Recommendation]:
        """Generate recommendations aligned with stated business goals."""
        recs = []
        for goal in goals:
            recs.append(Recommendation(
                title=f"Align Analytics with Goal: {goal}",
                description=f"Ensure analysis outputs directly support '{goal}' objective.",
                category=RecommendationCategory.OPTIMIZATION,
                priority=RecommendationPriority.HIGH,
                confidence=0.9,
                supporting_data={"goal": goal},
                suggested_actions=[
                    "Define KPIs that measure progress toward this goal",
                    "Create automated dashboards for stakeholders",
                    "Set up automated alerts for goal deviation",
                ],
                effort_estimate="medium",
            ))
        return recs

    # ------------------------------------------------------------------ #
    # Summary Generation
    # ------------------------------------------------------------------ #

    def _generate_executive_summary(self, recs: list[Recommendation], ctx: dict[str, Any]) -> str:
        if not recs:
            return "No specific recommendations generated from current analyses."

        critical = len([r for r in recs if r.priority == RecommendationPriority.CRITICAL])
        high = len([r for r in recs if r.priority == RecommendationPriority.HIGH])
        opp = len([r for r in recs if r.category == RecommendationCategory.OPPORTUNITY])
        risk = len([r for r in recs if r.category == RecommendationCategory.RISK])

        parts = [
            f"Generated {len(recs)} actionable recommendations "
            f"({critical} critical, {high} high priority)."
        ]

        if opp > 0:
            parts.append(f"{opp} opportunities identified for growth and optimization.")
        if risk > 0:
            parts.append(f"{risk} risks flagged requiring attention.")

        quick_wins = len([r for r in recs if r.priority == RecommendationPriority.HIGH and r.effort_estimate == "low"])
        if quick_wins:
            parts.append(f"{quick_wins} quick wins available for immediate action.")

        return " ".join(parts)