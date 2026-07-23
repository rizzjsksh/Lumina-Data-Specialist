"""Data Cleaning Module.

Handles:
- Missing values (multiple strategies)
- Duplicate detection and removal
- Outlier detection and removal (Z-score, IQR, Isolation Forest)
- Type conversion
- Normalization/Standardization
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler, MaxAbsScaler, PowerTransformer

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    CleaningResult,
    CleaningRule,
    MissingValueStrategy,
    NormalizationMethod,
    OutlierMethod,
)


class DataCleaner:
    """Comprehensive data cleaning pipeline."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df
        self._rules_applied: list[CleaningRule] = []
        self._original_shape = df.shape
        self._columns_modified: set[str] = set()

    # ------------------------------------------------------------------ #
    # Missing Values
    # ------------------------------------------------------------------ #

    def handle_missing(
        self,
        strategy: MissingValueStrategy = MissingValueStrategy.MEDIAN,
        columns: list[str] | None = None,
        constant_value: Any = None,
    ) -> "DataCleaner":
        """Handle missing values in specified columns."""
        cols = columns or self.df.columns
        numeric_cols = [c for c in cols if self._is_numeric(c)]

        for col in cols:
            if self.df.native[col].isna().any() if hasattr(self.df.native[col], 'isna') else self.df.native[col].null_count() > 0:
                if strategy == MissingValueStrategy.DROP:
                    self.df = self.df.dropna(subset=[col])
                elif strategy == MissingValueStrategy.MEAN and col in numeric_cols:
                    mean_val = self._get_mean(col)
                    self.df = self.df.fillna(mean_val, subset=[col])
                elif strategy == MissingValueStrategy.MEDIAN and col in numeric_cols:
                    median_val = self._get_median(col)
                    self.df = self.df.fillna(median_val, subset=[col])
                elif strategy == MissingValueStrategy.MODE:
                    mode_val = self._get_mode(col)
                    self.df = self.df.fillna(mode_val, subset=[col])
                elif strategy == MissingValueStrategy.CONSTANT:
                    self.df = self.df.fillna(constant_value, subset=[col])
                elif strategy == MissingValueStrategy.FORWARD_FILL:
                    self.df = self._forward_fill(col)
                elif strategy == MissingValueStrategy.BACKWARD_FILL:
                    self.df = self._backward_fill(col)
                elif strategy == MissingValueStrategy.INTERPOLATE and col in numeric_cols:
                    self.df = self._interpolate(col)

                self._rules_applied.append(CleaningRule(
                    column=col,
                    action="fill_missing",
                    params={"strategy": strategy.value, "constant": constant_value}
                ))
                self._columns_modified.add(col)

        return self

    def _get_mean(self, col: str) -> float:
        if self.df.engine == "pandas":
            return float(self.df.native[col].mean())
        return float(self.df.native[col].mean())

    def _get_median(self, col: str) -> float:
        if self.df.engine == "pandas":
            return float(self.df.native[col].median())
        return float(self.df.native[col].median())

    def _get_mode(self, col: str) -> Any:
        if self.df.engine == "pandas":
            mode = self.df.native[col].mode()
            return mode.iloc[0] if len(mode) > 0 else None
        mode = self.df.native[col].mode()
        return mode[0] if len(mode) > 0 else None

    def _forward_fill(self, col: str) -> DataFrameWrapper:
        if self.df.engine == "pandas":
            self.df.native[col] = self.df.native[col].ffill()
        else:
            self.df = self.df.assign(**{col: self.df.native[col].forward_fill()})
        return self.df

    def _backward_fill(self, col: str) -> DataFrameWrapper:
        if self.df.engine == "pandas":
            self.df.native[col] = self.df.native[col].bfill()
        else:
            self.df = self.df.assign(**{col: self.df.native[col].backward_fill()})
        return self.df

    def _interpolate(self, col: str) -> DataFrameWrapper:
        if self.df.engine == "pandas":
            self.df.native[col] = self.df.native[col].interpolate()
        else:
            self.df = self.df.assign(**{col: self.df.native[col].interpolate()})
        return self.df

    # ------------------------------------------------------------------ #
    # Duplicates
    # ------------------------------------------------------------------ #

    def remove_duplicates(
        self,
        subset: list[str] | None = None,
        keep: str = "first",
    ) -> "DataCleaner":
        """Remove duplicate rows."""
        original_rows = self.df.shape[0]
        self.df = self.df.drop_duplicates(subset=subset, keep=keep)
        removed = original_rows - self.df.shape[0]

        self._rules_applied.append(CleaningRule(
            column="__all__",
            action="remove_duplicates",
            params={"subset": subset, "keep": keep, "removed": removed}
        ))
        return self

    # ------------------------------------------------------------------ #
    # Outliers
    # ------------------------------------------------------------------ #

    def remove_outliers(
        self,
        method: OutlierMethod = OutlierMethod.IQR,
        columns: list[str] | None = None,
        threshold: float = 3.0,
    ) -> "DataCleaner":
        """Detect and remove outliers using specified method."""
        cols = columns or [c for c in self.df.columns if self._is_numeric(c)]
        original_rows = self.df.shape[0]

        for col in cols:
            if not self._is_numeric(col):
                continue

            if method == OutlierMethod.Z_SCORE:
                mask = self._z_score_mask(col, threshold)
            elif method == OutlierMethod.MODIFIED_Z_SCORE:
                mask = self._modified_z_score_mask(col, threshold)
            elif method == OutlierMethod.IQR:
                mask = self._iqr_mask(col, threshold)
            elif method == OutlierMethod.ISOLATION_FOREST:
                mask = self._isolation_forest_mask(col)
            else:
                continue

            # Keep non-outliers
            if self.df.engine == "pandas":
                self.df.native = self.df.native[mask]
            else:
                import polars as pl
                self.df = DataFrameWrapper(self.df.native.filter(pl.Series(mask)), "polars")

        removed = original_rows - self.df.shape[0]
        self._rules_applied.append(CleaningRule(
            column=",".join(cols),
            action="remove_outliers",
            params={"method": method.value, "threshold": threshold, "removed": removed}
        ))
        self._columns_modified.update(cols)
        return self

    def _z_score_mask(self, col: str, threshold: float) -> np.ndarray:
        """Create boolean mask for non-outliers using Z-score."""
        values = self._get_column_values(col)
        z_scores = np.abs(stats.zscore(values, nan_policy='omit'))
        return z_scores < threshold

    def _modified_z_score_mask(self, col: str, threshold: float) -> np.ndarray:
        """Create mask using Modified Z-score (more robust)."""
        values = self._get_column_values(col)
        median = np.nanmedian(values)
        mad = np.nanmedian(np.abs(values - median))
        if mad == 0:
            return np.ones(len(values), dtype=bool)
        modified_z = 0.6745 * (values - median) / mad
        return np.abs(modified_z) < threshold

    def _iqr_mask(self, col: str, multiplier: float) -> np.ndarray:
        """Create mask using IQR method."""
        values = self._get_column_values(col)
        q1, q3 = np.nanpercentile(values, [25, 75])
        iqr = q3 - q1
        lower = q1 - multiplier * iqr
        upper = q3 + multiplier * iqr
        return (values >= lower) & (values <= upper)

    def _isolation_forest_mask(self, col: str) -> np.ndarray:
        """Create mask using Isolation Forest."""
        values = self._get_column_values(col).reshape(-1, 1)
        clf = IsolationForest(contamination=0.1, random_state=42)
        preds = clf.fit_predict(values)
        return preds == 1  # 1 = inlier, -1 = outlier

    # ------------------------------------------------------------------ #
    # Type Conversion
    # ------------------------------------------------------------------ #

    def convert_types(self, mapping: dict[str, str]) -> "DataCleaner":
        """Convert column types."""
        type_map = {
            "int": "int64",
            "float": "float64",
            "str": "string",
            "bool": "bool",
            "datetime": "datetime64[ns]",
            "date": "datetime64[ns]",
            "category": "category",
        }

        for col, target_type in mapping.items():
            if col not in self.df.columns:
                continue
            pandas_type = type_map.get(target_type, target_type)
            self.df = self.df.astype({col: pandas_type})
            self._rules_applied.append(CleaningRule(
                column=col,
                action="convert_type",
                params={"target_type": target_type}
            ))
            self._columns_modified.add(col)
        return self

    # ------------------------------------------------------------------ #
    # Normalization / Standardization
    # ------------------------------------------------------------------ #

    def normalize(
        self,
        method: NormalizationMethod = NormalizationMethod.Z_SCORE,
        columns: list[str] | None = None,
    ) -> "DataCleaner":
        """Normalize or standardize numeric columns."""
        cols = columns or [c for c in self.df.columns if self._is_numeric(c)]

        for col in cols:
            if not self._is_numeric(col):
                continue

            values = self._get_column_values(col).reshape(-1, 1)

            if method == NormalizationMethod.MIN_MAX:
                scaler = MinMaxScaler()
            elif method == NormalizationMethod.Z_SCORE:
                scaler = StandardScaler()
            elif method == NormalizationMethod.ROBUST:
                scaler = RobustScaler()
            elif method == NormalizationMethod.MAX_ABS:
                scaler = MaxAbsScaler()
            elif method == NormalizationMethod.LOG:
                values = np.log1p(np.abs(values))
                self._set_column_values(col, values.flatten())
                continue
            elif method in (NormalizationMethod.BOX_COX, NormalizationMethod.YEO_JOHNSON):
                scaler = PowerTransformer(method=method.value.replace("_", "-"))
            else:
                continue

            scaled = scaler.fit_transform(values)
            self._set_column_values(col, scaled.flatten())

            self._rules_applied.append(CleaningRule(
                column=col,
                action="normalize",
                params={"method": method.value}
            ))
            self._columns_modified.add(col)

        return self

    # ------------------------------------------------------------------ #
    # Build Result
    # ------------------------------------------------------------------ #

    def build(self) -> CleaningResult:
        """Return the cleaning result with statistics."""
        return CleaningResult(
            original_rows=self._original_shape[0],
            cleaned_rows=self.df.shape[0],
            removed_rows=self._original_shape[0] - self.df.shape[0],
            rules_applied=self._rules_applied,
            columns_modified=list(self._columns_modified),
            quality_improvement=self._calculate_quality_improvement(),
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _is_numeric(self, col: str) -> bool:
        dtype = self.df.dtypes.get(col, "")
        return any(t in dtype.lower() for t in ["int", "float", "numeric"])

    def _get_column_values(self, col: str) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[col].to_numpy(dtype=float)
        return self.df.native[col].to_numpy()

    def _set_column_values(self, col: str, values: np.ndarray) -> None:
        if self.df.engine == "pandas":
            self.df.native[col] = values
        else:
            import polars as pl
            self.df = self.df.assign(**{col: pl.Series(values)})

    def _calculate_quality_improvement(self) -> float:
        """Estimate quality improvement (0-1)."""
        if not self._rules_applied:
            return 0.0
        # Simple heuristic based on rules applied and rows cleaned
        rows_cleaned_pct = (self._original_shape[0] - self.df.shape[0]) / self._original_shape[0]
        return min(1.0, rows_cleaned_pct + 0.1 * len(self._rules_applied))