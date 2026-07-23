"""Profiling Module.

Generates comprehensive data quality reports including:
- Summary statistics
- Column distributions
- Null analysis
- Cardinality
- Data quality scoring
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    ColumnProfile,
    DataQualityReport,
)


class DataProfiler:
    """Comprehensive data profiling and quality assessment."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def profile(self, sample_size: int | None = None) -> DataQualityReport:
        """Generate full data quality report."""
        # Sample if requested
        work_df = self.df
        if sample_size and self.df.shape[0] > sample_size:
            if self.df.engine == "pandas":
                work_df = DataFrameWrapper(self.df.native.sample(n=sample_size, random_state=42), self.df.engine)
            else:
                work_df = DataFrameWrapper(self.df.native.sample(n=sample_size, seed=42), self.df.engine)

        column_profiles = []
        for col in work_df.columns:
            profile = self._profile_column(work_df, col)
            column_profiles.append(profile)

        # Duplicate analysis
        dup_count = self._count_duplicates(work_df)
        dup_pct = dup_count / work_df.shape[0] * 100 if work_df.shape[0] > 0 else 0

        # Overall quality score
        quality_score = self._calculate_quality_score(column_profiles, dup_pct)

        # Generate issues and recommendations
        issues = self._identify_issues(column_profiles, dup_count)
        recommendations = self._generate_recommendations(column_profiles, dup_count)

        return DataQualityReport(
            total_rows=work_df.shape[0],
            total_columns=work_df.shape[1],
            memory_usage_mb=work_df.memory_usage / (1024 * 1024),
            column_profiles=column_profiles,
            duplicate_rows=dup_count,
            duplicate_pct=dup_pct,
            quality_score=quality_score,
            issues=issues,
            recommendations=recommendations,
        )

    def profile_column(self, column: str) -> ColumnProfile:
        """Profile a single column."""
        return self._profile_column(self.df, column)

    # ------------------------------------------------------------------ #
    # Column Profiling
    # ------------------------------------------------------------------ #

    def _profile_column(self, df: DataFrameWrapper, col: str) -> ColumnProfile:
        """Profile a single column comprehensively."""
        series = df.native[col]
        dtype = str(df.dtypes.get(col, "unknown"))
        nullable = self._has_nulls(series)
        null_count = self._count_nulls(series)
        null_pct = null_count / df.shape[0] * 100 if df.shape[0] > 0 else 0
        unique_count = self._count_unique(series)
        unique_pct = unique_count / df.shape[0] * 100 if df.shape[0] > 0 else 0
        memory_usage = self._column_memory(series)

        profile = ColumnProfile(
            name=col,
            dtype=dtype,
            nullable=nullable,
            null_count=null_count,
            null_pct=null_pct,
            unique_count=unique_count,
            unique_pct=unique_pct,
            memory_usage=memory_usage,
        )

        # Numeric-specific stats
        if self._is_numeric(series):
            values = self._get_values(series)
            profile.mean = float(np.nanmean(values))
            profile.median = float(np.nanmedian(values))
            profile.std = float(np.nanstd(values))
            profile.min_val = float(np.nanmin(values))
            profile.max_val = float(np.nanmax(values))
            profile.percentiles = {
                p: float(np.nanpercentile(values, p))
                for p in [1, 5, 10, 25, 50, 75, 90, 95, 99]
            }
            # Outlier detection
            q1, q3 = np.nanpercentile(values, [25, 75])
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outliers = np.sum((values < lower) | (values > upper))
            profile.has_outliers = outliers > 0
            profile.outlier_count = int(outliers)

            # Skewness and kurtosis
            try:
                profile.skewness = float(stats.skew(values, nan_policy='omit'))
                profile.kurtosis = float(stats.kurtosis(values, nan_policy='omit'))
            except Exception:
                pass

        # Categorical stats
        elif self._is_categorical(series):
            top_vals = self._get_top_values(series, n=10)
            profile.top_values = top_vals
            profile.is_constant = unique_count == 1
            profile.is_unique = unique_count == df.shape[0]

        return profile

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _has_nulls(self, series: Any) -> bool:
        if hasattr(series, 'isna'):
            return series.isna().any()
        return series.null_count() > 0

    def _count_nulls(self, series: Any) -> int:
        if hasattr(series, 'isna'):
            return int(series.isna().sum())
        return int(series.null_count())

    def _count_unique(self, series: Any) -> int:
        if hasattr(series, 'nunique'):
            return int(series.nunique())
        return int(series.n_unique())

    def _column_memory(self, series: Any) -> int:
        if hasattr(series, 'memory_usage'):
            return int(series.memory_usage(deep=True))
        return int(series.estimated_size())

    def _is_numeric(self, series: Any) -> bool:
        if hasattr(series, 'dtype'):
            dtype = series.dtype
            return np.issubdtype(dtype, np.number)
        return series.dtype in ('Int64', 'Int32', 'Float64', 'Float32')

    def _is_categorical(self, series: Any) -> bool:
        if hasattr(series, 'dtype'):
            dtype = series.dtype
            return dtype.name in ('object', 'category', 'string')
        return series.dtype in ('Utf8', 'Categorical')

    def _get_values(self, series: Any) -> np.ndarray:
        if hasattr(series, 'to_numpy'):
            return series.to_numpy(dtype=float)
        return series.to_numpy()

    def _get_top_values(self, series: Any, n: int = 10) -> list[tuple[Any, int]]:
        if hasattr(series, 'value_counts'):
            vc = series.value_counts().head(n)
            return list(zip(vc.index, vc.values))
        vc = series.value_counts().head(n)
        return list(zip(vc[0], vc[1]))

    def _count_duplicates(self, df: DataFrameWrapper) -> int:
        if df.engine == "pandas":
            return int(df.native.duplicated().sum())
        return int(df.native.n_rows - df.drop_duplicates().shape[0])

    def _calculate_quality_score(self, profiles: list[ColumnProfile], dup_pct: float) -> float:
        """Calculate overall quality score 0-100."""
        if not profiles:
            return 0.0

        score = 100.0
        # Penalize nulls
        avg_null_pct = np.mean([p.null_pct for p in profiles])
        score -= avg_null_pct * 0.5
        # Penalize duplicates
        score -= dup_pct * 0.3
        # Penalize constant columns
        constant_cols = sum(1 for p in profiles if p.is_constant)
        score -= constant_cols * 2
        # Penalize high cardinality with low data
        high_card_low_data = sum(1 for p in profiles if p.unique_pct > 95 and p.null_pct < 5)
        score -= high_card_low_data * 1
        return max(0.0, min(100.0, score))

    def _identify_issues(
        self, profiles: list[ColumnProfile], dup_count: int
    ) -> list[dict[str, Any]]:
        issues = []
        for p in profiles:
            if p.null_pct > 50:
                issues.append({
                    "type": "high_nulls",
                    "column": p.name,
                    "severity": "high",
                    "message": f"Column {p.name} has {p.null_pct:.1f}% null values",
                })
            if p.is_constant:
                issues.append({
                    "type": "constant_column",
                    "column": p.name,
                    "severity": "medium",
                    "message": f"Column {p.name} has only one unique value",
                })
            if p.has_outliers and p.outlier_count > p.unique_count * 0.05:
                issues.append({
                    "type": "many_outliers",
                    "column": p.name,
                    "severity": "medium",
                    "message": f"Column {p.name} has {p.outlier_count} outliers",
                })
        if dup_count > 0:
            issues.append({
                "type": "duplicate_rows",
                "severity": "low" if dup_count < 10 else "medium",
                "message": f"Found {dup_count} duplicate rows",
            })
        return issues

    def _generate_recommendations(
        self, profiles: list[ColumnProfile], dup_count: int
    ) -> list[str]:
        recs = []
        if any(p.null_pct > 30 for p in profiles):
            recs.append("Consider imputing missing values for columns with >30% nulls")
        if any(p.is_constant for p in profiles):
            recs.append("Remove constant columns as they provide no information")
        if any(p.has_outliers for p in profiles):
            recs.append("Investigate and handle outliers in numeric columns")
        if dup_count > 0:
            recs.append("Remove or deduplicate duplicate rows")
        high_card = [p for p in profiles if p.unique_pct > 90 and not p.is_numeric()]
        if high_card:
            recs.append(f"Consider encoding high-cardinality categorical columns: {[p.name for p in high_card[:3]]}")
        return recs