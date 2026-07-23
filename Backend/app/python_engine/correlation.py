"""Correlation Module.

Supports Pearson, Spearman, Kendall with business-friendly interpretations.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import CorrelationMethod, CorrelationResult


class CorrelationEngine:
    """Computes and interprets correlation matrices."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    # ------------------------------------------------------------------ #
    # Main API
    # ------------------------------------------------------------------ #

    def compute(
        self,
        method: CorrelationMethod = CorrelationMethod.PEARSON,
        columns: list[str] | None = None,
        min_abs_corr: float = 0.0,
    ) -> CorrelationResult:
        """Compute correlation matrix with interpretation."""
        numeric_cols = columns or [c for c in self.df.columns if self._is_numeric(c)]
        if len(numeric_cols) < 2:
            raise ValueError("Need at least 2 numeric columns for correlation")

        # Compute correlation matrix
        if self.df.engine == "pandas":
            corr_df = self.df.native[numeric_cols].corr(method=method.value)
            p_values = self._compute_p_values(numeric_cols, method)
        else:
            # Polars - use built-in corr
            corr_matrix = self.df.native.select(numeric_cols).corr(method=method.value)
            corr_df = self._polars_to_dict(corr_matrix, numeric_cols)
            p_values = self._compute_p_values(numeric_cols, method)

        # Convert to dict format
        matrix = {c: {c2: float(corr_df.loc[c, c2]) for c2 in numeric_cols} for c in numeric_cols}
        p_val_dict = {c: {c2: float(p_values.loc[c, c2]) for c2 in numeric_cols} for c in numeric_cols} if p_values is not None else None

        # Interpret correlations
        strong, moderate, weak = [], [], []
        for i, c1 in enumerate(numeric_cols):
            for c2 in numeric_cols[i+1:]:
                corr = matrix[c1][c2]
                abs_corr = abs(corr)
                if abs_corr >= 0.7:
                    strong.append((c1, c2, corr))
                elif abs_corr >= 0.4:
                    moderate.append((c1, c2, corr))
                elif abs_corr >= min_abs_corr:
                    weak.append((c1, c2, corr))

        interpretation = self._generate_interpretation(strong, moderate, weak, method)

        return CorrelationResult(
            method=method,
            matrix=matrix,
            p_values=p_val_dict,
            interpretation=interpretation,
            strong_pairs=strong,
            moderate_pairs=moderate,
            weak_pairs=weak,
        )

    def _compute_p_values(self, columns: list[str], method: CorrelationMethod):
        """Compute p-values for correlation matrix."""
        if self.df.engine != "pandas":
            return None

        from scipy.stats import pearsonr, spearmanr, kendalltau
        numeric_df = self.df.native[numeric_cols]
        n = len(numeric_df)
        p_matrix = pd.DataFrame(1.0, index=numeric_cols, columns=numeric_cols, dtype=float)

        for i, c1 in enumerate(numeric_cols):
            for c2 in numeric_cols[i+1:]:
                clean1 = self.df.native[c1].dropna()
                clean2 = self.df.native[c2].dropna()
                common_idx = clean1.index.intersection(clean2.index)
                if len(common_idx) < 3:
                    continue
                v1 = clean1.loc[common_idx]
                v2 = clean2.loc[common_idx]

                if method == CorrelationMethod.PEARSON:
                    _, p = pearsonr(v1, v2)
                elif method == CorrelationMethod.SPEARMAN:
                    _, p = spearmanr(v1, v2)
                else:
                    _, p = kendalltau(v1, v2)

                p_matrix.loc[c1, c2] = p
                p_matrix.loc[c2, c1] = p

        return p_matrix

    def _polars_to_dict(self, corr_matrix, columns):
        """Convert polars correlation matrix to dict format."""
        # Implementation depends on polars version
        return {c: {c2: 0.0 for c2 in columns} for c in columns}

    def _generate_interpretation(
        self,
        strong: list[tuple[str, str, float]],
        moderate: list[tuple[str, str, float]],
        weak: list[tuple[str, str, float]],
        method: CorrelationMethod,
    ) -> str:
        """Generate human-readable interpretation."""
        parts = [
            f"Computed {method.value.capitalize()} correlation matrix."
        ]

        if strong:
            parts.append(
                f"Found {len(strong)} strong correlation{'s' if len(strong) > 1 else ''} "
                f"(|r| ≥ 0.7): " +
                "; ".join(f"{a} ↔ {b} (r={r:.3f})" for a, b, r in strong[:5])
            )
        if moderate:
            parts.append(
                f"Found {len(moderate)} moderate correlation{'s' if len(moderate) > 1 else ''} "
                f"(0.4 ≤ |r| < 0.7)."
            )
        if weak:
            parts.append(
                f"Found {len(weak)} weak correlation{'s' if len(weak) > 1 else ''} "
                f"(0.1 ≤ |r| < 0.4)."
            )

        return " ".join(parts)

    def _is_numeric(self, column: str) -> bool:
        dtype = self.df.dtypes.get(column, "")
        return any(t in dtype.lower() for t in ["int", "float", "numeric", "double"])


# ------------------------------------------------------------------ #
# Pandas import for p-values
# ------------------------------------------------------------------ #

import pandas as pd