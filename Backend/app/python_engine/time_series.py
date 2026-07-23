"""Time Series Analysis Module.

Supports:
- Rolling averages
- Growth rates
- Period comparison (YoY, MoM, WoW)
- Trend analysis
- Seasonality analysis
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    PeriodComparison,
    TimeSeriesResult,
)


class TimeSeriesAnalyzer:
    """Comprehensive time series analysis."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def analyze(
        self,
        target: str,
        time_column: str,
        windows: list[int] | None = None,
        periods: list[tuple[str, str]] | None = None,
    ) -> TimeSeriesResult:
        """Analyze time series data."""
        if target not in self.df.columns:
            raise ValueError(f"Target column '{target}' not found")
        if time_column not in self.df.columns:
            raise ValueError(f"Time column '{time_column}' not found")

        # Prepare time series
        ts = self._prepare_series(target, time_column)
        dates = self._get_dates(time_column)

        if windows is None:
            windows = [7, 30, 90]

        # Rolling averages
        rolling_avgs = {}
        for w in windows:
            rolling_avgs[w] = self._rolling_average(target, w).tolist()

        # Growth rates
        growth_rates = self._growth_rates(target).tolist()

        # Period comparisons
        period_comparisons = self._compare_periods(target, time_column, periods)

        # Trend
        trend = self._detect_trend(target)

        # Seasonality
        seasonality = self._detect_seasonality(target)

        interpretation = self._generate_interpretation(
            target, rolling_avgs, growth_rates, period_comparisons, trend
        )

        return TimeSeriesResult(
            rolling_averages=rolling_avgs,
            growth_rates=growth_rates,
            period_comparisons=period_comparisons,
            trend=trend,
            seasonality_strength=seasonality.get('strength') if seasonality else None,
            business_interpretation=interpretation,
        )

    # ------------------------------------------------------------------ #
    # Analysis Methods
    # ------------------------------------------------------------------ #

    def _prepare_series(self, target: str, time_column: str) -> pd.Series:
        """Prepare sorted time series."""
        if self.df.engine == "pandas":
            df = self.df.native[[time_column, target]].copy()
            df[time_column] = pd.to_datetime(df[time_column])
            df = df.sort_values(time_column).set_index(time_column)
            return df[target]
        import polars as pl
        df = self.df.native.select([time_column, target]).sort(time_column)
        dates = pl.to_datetime(df[time_column]).to_list()
        values = df[target].to_list()
        return pd.Series(values, index=pd.to_datetime(dates))

    def _get_dates(self, time_column: str) -> list[datetime]:
        if self.df.engine == "pandas":
            return pd.to_datetime(self.df.native[time_column]).sort_values().tolist()
        import polars as pl
        return pl.to_datetime(self.df.native[time_column]).sort().to_list()

    def _rolling_average(self, target: str, window: int) -> np.ndarray:
        series = self._prepare_series(target, self.df.columns[0])  # assumes first col is time
        return series.rolling(window=window, min_periods=1).mean().to_numpy()

    def _growth_rates(self, target: str) -> np.ndarray:
        series = self._prepare_series(target, self.df.columns[0])
        pct_change = series.pct_change()
        return pct_change.replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy()

    def _compare_periods(
        self,
        target: str,
        time_column: str,
        periods: list[tuple[str, str]] | None,
    ) -> list[PeriodComparison]:
        """Compare values across specified periods."""
        series = self._prepare_series(target, time_column)

        if periods is None:
            # Default: YoY, MoM, WoW
            periods = [
                ("Last Year", "This Year"),
                ("Last Month", "This Month"),
                ("Last Week", "This Week"),
            ]

        comparisons = []
        for period_a, period_b in periods:
            # Parse period names to date ranges
            end_date = series.index.max()
            if period_b == "This Year":
                start_b = end_date.replace(month=1, day=1)
            elif period_b == "This Month":
                start_b = end_date.replace(day=1)
            elif period_b == "This Week":
                start_b = end_date - pd.Timedelta(days=end_date.weekday())
            else:
                continue

            if period_a == "Last Year":
                start_a = start_b - pd.DateOffset(years=1)
                end_a = start_b - pd.DateOffset(days=1)
            elif period_a == "Last Month":
                start_a = (start_b - pd.DateOffset(months=1)).replace(day=1)
                end_a = start_b - pd.DateOffset(days=1)
            elif period_a == "Last Week":
                start_a = start_b - pd.DateOffset(weeks=1)
                end_a = start_b - pd.DateOffset(days=1)
            else:
                continue

            val_a = series[(series.index >= start_a) & (series.index <= end_a)].mean()
            val_b = series[(series.index >= start_b) & (series.index <= end_date)].mean()

            if np.isnan(val_a) or np.isnan(val_b):
                continue

            abs_change = val_b - val_a
            pct_change = (abs_change / abs(val_a)) * 100 if val_a != 0 else 0

            comparisons.append(PeriodComparison(
                period_a_name=period_a,
                period_b_name=period_b,
                metric=target,
                value_a=float(val_a),
                value_b=float(val_b),
                absolute_change=float(abs_change),
                pct_change=float(pct_change),
                direction="increase" if abs_change > 0 else "decrease" if abs_change < 0 else "stable",
            ))

        return comparisons

    def _detect_trend(self, target: str) -> str:
        series = self._prepare_series(target, self.df.columns[0])
        if len(series) < 3:
            return "stable"
        x = np.arange(len(series))
        slope, _, _, _, _ = stats.linregress(x, series.values)
        if slope > 0.01 * series.std():
            return "increasing"
        elif slope < -0.01 * series.std():
            return "decreasing"
        return "stable"

    def _detect_seasonality(self, target: str) -> dict[str, float] | None:
        """Detect seasonality using autocorrelation."""
        series = self._prepare_series(target, self.df.columns[0])
        if len(series) < 20:
            return None

        from statsmodels.tsa.stattools import acf
        try:
            acf_vals = acf(series.dropna(), nlags=min(50, len(series)//2))
            # Find seasonal peak
            for i in range(7, len(acf_vals)):  # Skip first week
                if acf_vals[i] > 0.3:
                    return {'period': i, 'strength': float(acf_vals[i])}
        except Exception:
            pass
        return None

    def _generate_interpretation(
        self,
        target: str,
        rolling_avgs: dict[int, list[float]],
        growth_rates: list[float],
        period_comparisons: list[PeriodComparison],
        trend: str,
    ) -> str:
        parts = [
            f"Time series analysis of {target} shows a {trend} trend."
        ]

        if period_comparisons:
            for pc in period_comparisons:
                parts.append(
                    f"{pc.metric} {pc.direction}d by {abs(pc.pct_change):.1f}% "
                    f"({pc.period_b_name} vs {pc.period_a_name})."
                )

        if growth_rates:
            recent_growth = np.nanmean(growth_rates[-10:]) if len(growth_rates) >= 10 else np.nanmean(growth_rates)
            if recent_growth > 0.01:
                parts.append(f"Recent average growth rate: {recent_growth*100:.2f}% per period.")
            elif recent_growth < -0.01:
                parts.append(f"Recent average decline: {abs(recent_growth)*100:.2f}% per period.")

        return " ".join(parts)