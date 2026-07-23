"""Statistics Module.

Comprehensive descriptive statistics, confidence intervals, and distribution analysis.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import ConfidenceInterval, ConfidenceLevel, DescriptiveStats


class StatisticsEngine:
    """Computes descriptive statistics and confidence intervals."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    # ------------------------------------------------------------------ #
    # Descriptive Statistics
    # ------------------------------------------------------------------ #

    def describe_column(self, column: str, percentiles: list[float] | None = None) -> DescriptiveStats:
        """Compute comprehensive descriptive statistics for a numeric column."""
        if not self._is_numeric(column):
            raise ValueError(f"Column '{column}' is not numeric")

        values = self._get_values(column)
        clean_values = values[~np.isnan(values)]

        if len(clean_values) == 0:
            raise ValueError(f"Column '{column}' has no valid numeric values")

        if percentiles is None:
            percentiles = [1, 5, 10, 25, 50, 75, 90, 95, 99]

        return DescriptiveStats(
            count=len(clean_values),
            mean=float(np.mean(clean_values)),
            median=float(np.median(clean_values)),
            mode=self._compute_mode(clean_values),
            variance=float(np.var(clean_values, ddof=1)),
            std=float(np.std(clean_values, ddof=1)),
            min_val=float(np.min(clean_values)),
            max_val=float(np.max(clean_values)),
            range_val=float(np.max(clean_values) - np.min(clean_values)),
            percentiles={int(p): float(np.percentile(clean_values, p)) for p in percentiles},
            skewness=float(stats.skew(clean_values)),
            kurtosis=float(stats.kurtosis(clean_values)),
            cv=float(np.std(clean_values, ddof=1) / np.mean(clean_values)) if np.mean(clean_values) != 0 else 0.0,
            mad=float(np.median(np.abs(clean_values - np.median(clean_values)))),
        )

    def describe_all_numeric(self, percentiles: list[float] | None = None) -> dict[str, DescriptiveStats]:
        """Compute descriptive stats for all numeric columns."""
        results = {}
        for col in self.df.columns:
            if self._is_numeric(col):
                try:
                    results[col] = self.describe_column(col, percentiles)
                except Exception:
                    continue
        return results

    # ------------------------------------------------------------------ #
    # Confidence Intervals
    # ------------------------------------------------------------------ #

    def confidence_interval_mean(
        self,
        column: str,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
    ) -> ConfidenceInterval:
        """Confidence interval for the mean (t-distribution)."""
        values = self._get_clean_values(column)
        n = len(values)
        if n < 2:
            raise ValueError("Need at least 2 observations")

        mean = float(np.mean(values))
        se = float(stats.sem(values))
        t_critical = stats.t.ppf((1 + confidence) / 2, n - 1)
        margin = t_critical * se

        return ConfidenceInterval(
            lower=mean - margin,
            upper=mean + margin,
            confidence_level=float(confidence),
            statistic="mean",
            estimate=mean,
        )

    def confidence_interval_proportion(
        self,
        column: str,
        value: Any,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
    ) -> ConfidenceInterval:
        """Confidence interval for a proportion (categorical column)."""
        values = self._get_values(column)
        clean = values[~np.isnan(values)] if np.issubdtype(values.dtype, np.number) else values
        n = len(clean)
        if n == 0:
            raise ValueError("No observations")

        successes = np.sum(clean == value)
        p = successes / n

        # Wilson score interval
        z = stats.norm.ppf((1 + confidence) / 2)
        denominator = 1 + z**2 / n
        center = (p + z**2 / (2 * n)) / denominator
        margin = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denominator

        return ConfidenceInterval(
            lower=center - margin,
            upper=center + margin,
            confidence_level=float(confidence),
            statistic="proportion",
            estimate=p,
        )

    def confidence_interval_variance(
        self,
        column: str,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
    ) -> ConfidenceInterval:
        """Confidence interval for variance (chi-squared distribution)."""
        values = self._get_clean_values(column)
        n = len(values)
        if n < 2:
            raise ValueError("Need at least 2 observations")

        var = float(np.var(values, ddof=1))
        chi2_lower = stats.chi2.ppf((1 - confidence) / 2, n - 1)
        chi2_upper = stats.chi2.ppf((1 + confidence) / 2, n - 1)

        lower = (n - 1) * var / chi2_upper
        upper = (n - 1) * var / chi2_lower

        return ConfidenceInterval(
            lower=lower,
            upper=upper,
            confidence_level=float(confidence),
            statistic="variance",
            estimate=var,
        )

    # ------------------------------------------------------------------ #
    # Distribution Tests
    # ------------------------------------------------------------------ #

    def test_normality(self, column: str, alpha: float = 0.05) -> dict[str, Any]:
        """Test if a column follows normal distribution."""
        values = self._get_clean_values(column)
        if len(values) < 3:
            return {"normal": None, "p_value": None, "test": "shapiro"}

        stat, p = stats.shapiro(values[:5000])  # Shapiro limited to 5000
        return {
            "normal": p > alpha,
            "p_value": float(p),
            "statistic": float(stat),
            "test": "shapiro_wilk",
        }

    def test_uniformity(self, column: str, alpha: float = 0.05) -> dict[str, Any]:
        """Test if a column follows uniform distribution."""
        values = self._get_clean_values(column)
        if len(values) < 10:
            return {"uniform": None, "p_value": None, "test": "ks"}

        # KS test against uniform
        stat, p = stats.kstest(values, 'uniform', args=(np.min(values), np.max(values)))
        return {
            "uniform": p > alpha,
            "p_value": float(p),
            "statistic": float(stat),
            "test": "kolmogorov_smirnov",
        }

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _is_numeric(self, column: str) -> bool:
        dtype = self.df.dtypes.get(column, "")
        return any(t in dtype.lower() for t in ["int", "float", "numeric", "double"])

    def _get_values(self, column: str) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[column].to_numpy(dtype=float)
        return self.df.native[column].to_numpy()

    def _get_clean_values(self, column: str) -> np.ndarray:
        vals = self._get_values(column)
        return vals[~np.isnan(vals)]

    def _compute_mode(self, values: np.ndarray) -> list[float]:
        mode_result = stats.mode(values, keepdims=True)
        if mode_result.count[0] > 1:
            return [float(mode_result.mode[0])]
        return []

    def _get_mode(self, column: str) -> Any:
        if self.df.engine == "pandas":
            mode = self.df.native[column].mode()
            return mode.iloc[0] if len(mode) > 0 else None
        mode = self.df.native[column].mode()
        return mode[0] if len(mode) > 0 else None