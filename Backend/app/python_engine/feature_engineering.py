"""Feature Engineering Module.

Supports:
- Encoding (one-hot, label, target, frequency)
- Scaling (standard, min-max, robust, max-abs, log)
- Feature selection (variance, correlation, mutual info, model-based)
- Transformation (polynomial, interaction, datetime extraction)
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.preprocessing import (
    OneHotEncoder,
    LabelEncoder,
    StandardScaler,
    MinMaxScaler,
    RobustScaler,
    MaxAbsScaler,
    PowerTransformer,
    KBinsDiscretizer,
)
from sklearn.feature_selection import (
    VarianceThreshold,
    SelectKBest,
    mutual_info_regression,
    mutual_info_classif,
    f_regression,
    f_classif,
)
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.inspection import permutation_importance

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    NormalizationMethod,
)


class FeatureEngineer:
    """Automated feature engineering pipeline."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    # ------------------------------------------------------------------ #
    # Encoding
    # ------------------------------------------------------------------ #

    def one_hot_encode(
        self,
        columns: list[str],
        drop_first: bool = True,
        max_categories: int = 50,
    ) -> "FeatureEngineer":
        """One-hot encode categorical columns."""
        for col in columns:
            if col not in self.df.columns:
                continue
            unique_count = self.df.native[col].nunique() if hasattr(self.df.native[col], 'nunique') else self.df.native[col].n_unique()
            if unique_count > max_categories:
                continue  # Skip high cardinality

            if self.df.engine == "pandas":
                dummies = pd.get_dummies(self.df.native[col], prefix=col, drop_first=drop_first)
                self.df = DataFrameWrapper(
                    pd.concat([self.df.native.drop(columns=[col]), dummies], axis=1),
                    "pandas"
                )
            else:
                import polars as pl
                dummies = self.df.native[col].to_dummies(drop_first=drop_first)
                self.df = DataFrameWrapper(
                    self.df.native.drop(col).hstack(dummies),
                    "polars"
                )
        return self

    def label_encode(self, columns: list[str]) -> "FeatureEngineer":
        """Label encode categorical columns."""
        for col in columns:
            if col not in self.df.columns:
                continue
            le = LabelEncoder()
            if self.df.engine == "pandas":
                self.df.native[col] = le.fit_transform(self.df.native[col].astype(str))
            else:
                self.df = self.df.assign(**{col: pl.Series(le.fit_transform(self.df.native[col].to_list()))})
        return self

    def target_encode(
        self,
        columns: list[str],
        target: str,
        smoothing: float = 10.0,
    ) -> "FeatureEngineer":
        """Target encoding for high-cardinality categoricals."""
        for col in columns:
            if col not in self.df.columns or target not in self.df.columns:
                continue

            if self.df.engine == "pandas":
                # Compute target means per category
                global_mean = self.df.native[target].mean()
                category_stats = self.df.native.groupby(col)[target].agg(['mean', 'count'])
                category_stats['smoothed'] = (
                    (category_stats['count'] * category_stats['mean'] + smoothing * global_mean) /
                    (category_stats['count'] + smoothing)
                )
                mapping = category_stats['smoothed'].to_dict()
                self.df.native[f"{col}_target_enc"] = self.df.native[col].map(mapping)
            else:
                # Polars implementation
                import polars as pl
                global_mean = self.df.native[target].mean()
                category_stats = self.df.native.group_by(col).agg([
                    pl.col(target).mean().alias('mean'),
                    pl.col(target).count().alias('count')
                ])
                category_stats = category_stats.with_columns([
                    ((pl.col('count') * pl.col('mean') + smoothing * global_mean) /
                     (pl.col('count') + smoothing)).alias('smoothed')
                ])
                mapping = dict(zip(category_stats[col].to_list(), category_stats['smoothed'].to_list()))
                self.df = self.df.assign(**{f"{col}_target_enc": pl.Series([mapping.get(v, global_mean) for v in self.df.native[col].to_list()])})
        return self

    def frequency_encode(self, columns: list[str]) -> "FeatureEngineer":
        """Frequency encoding for categorical columns."""
        for col in columns:
            if col not in self.df.columns:
                continue
            if self.df.engine == "pandas":
                freq = self.df.native[col].value_counts(normalize=True).to_dict()
                self.df.native[f"{col}_freq"] = self.df.native[col].map(freq)
            else:
                import polars as pl
                freq = self.df.native[col].value_counts(normalize=True)
                mapping = dict(zip(freq[col].to_list(), freq['proportion'].to_list()))
                self.df = self.df.assign(**{f"{col}_freq": pl.Series([mapping.get(v, 0) for v in self.df.native[col].to_list()])})
        return self

    # ------------------------------------------------------------------ #
    # Scaling / Normalization
    # ------------------------------------------------------------------ #

    def scale(
        self,
        columns: list[str],
        method: NormalizationMethod = NormalizationMethod.Z_SCORE,
    ) -> "FeatureEngineer":
        """Scale numeric columns."""
        scalers = {
            NormalizationMethod.MIN_MAX: MinMaxScaler(),
            NormalizationMethod.Z_SCORE: StandardScaler(),
            NormalizationMethod.ROBUST: RobustScaler(),
            NormalizationMethod.MAX_ABS: MaxAbsScaler(),
            NormalizationMethod.LOG: None,  # handled separately
            NormalizationMethod.BOX_COX: PowerTransformer(method='box-cox'),
            NormalizationMethod.YEO_JOHNSON: PowerTransformer(method='yeo-johnson'),
        }

        if method == NormalizationMethod.LOG:
            for col in columns:
                if self._is_numeric(col):
                    if self.df.engine == "pandas":
                        self.df.native[col] = np.log1p(np.abs(self.df.native[col])) * np.sign(self.df.native[col])
                    else:
                        self.df = self.df.assign(**{col: pl.Series(np.log1p(np.abs(self.df.native[col].to_numpy())) * np.sign(self.df.native[col].to_numpy()))})
        else:
            scaler = scalers.get(method)
            if scaler is None:
                return self

            for col in columns:
                if not self._is_numeric(col):
                    continue
                values = self._get_column_values(col).reshape(-1, 1)
                try:
                    scaled = scaler.fit_transform(values)
                    self._set_column_values(col, scaled.flatten())
                except Exception:
                    pass  # Skip columns that can't be scaled
        return self

    def discretize(
        self,
        columns: list[str],
        n_bins: int = 5,
        strategy: str = "quantile",
    ) -> "FeatureEngineer":
        """Bin continuous features into discrete intervals."""
        discretizer = KBinsDiscretizer(n_bins=n_bins, strategy=strategy, encode='ordinal')

        for col in columns:
            if not self._is_numeric(col):
                continue
            values = self._get_column_values(col).reshape(-1, 1)
            try:
                binned = discretizer.fit_transform(values).flatten()
                self._set_column_values(f"{col}_binned", binned.astype(int))
            except Exception:
                pass
        return self

    # ------------------------------------------------------------------ #
    # Feature Selection
    # ------------------------------------------------------------------ #

    def remove_low_variance(
        self,
        columns: list[str] | None = None,
        threshold: float = 0.01,
    ) -> "FeatureEngineer":
        """Remove features with low variance."""
        cols = columns or [c for c in self.df.columns if self._is_numeric(c)]
        if not cols:
            return self

        selector = VarianceThreshold(threshold=threshold)
        X = self._get_features(cols)
        selector.fit(X)
        keep = [cols[i] for i in selector.get_support(indices=True)]
        dropped = set(cols) - set(keep)

        if dropped:
            if self.df.engine == "pandas":
                self.df.native = self.df.native.drop(columns=list(dropped))
            else:
                self.df = DataFrameWrapper(self.df.native.drop(list(dropped)), "polars")
        return self

    def select_k_best(
        self,
        columns: list[str],
        target: str,
        k: int = 10,
        task: str = "regression",
    ) -> "FeatureEngineer":
        """Select top k features using statistical tests."""
        if target not in self.df.columns:
            return self

        X = self._get_features(columns)
        y = self._get_target_values(target)

        if task == "regression":
            selector = SelectKBest(score_func=f_regression, k=min(k, len(columns)))
        else:
            selector = SelectKBest(score_func=f_classif, k=min(k, len(columns)))

        try:
            selector.fit(X, y)
            keep = [columns[i] for i in selector.get_support(indices=True)]
            dropped = set(columns) - set(keep)
            if dropped:
                if self.df.engine == "pandas":
                    self.df.native = self.df.native.drop(columns=list(dropped))
                else:
                    self.df = DataFrameWrapper(self.df.native.drop(list(dropped)), "polars")
        except Exception:
            pass
        return self

    def remove_correlated(
        self,
        columns: list[str] | None = None,
        threshold: float = 0.95,
    ) -> "FeatureEngineer":
        """Remove highly correlated features."""
        cols = columns or [c for c in self.df.columns if self._is_numeric(c)]
        if len(cols) < 2:
            return self

        if self.df.engine == "pandas":
            corr_matrix = self.df.native[cols].corr().abs()
            upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
            to_drop = [c for c in upper.columns if any(upper[c] > threshold)]
            if to_drop:
                self.df.native = self.df.native.drop(columns=to_drop)
        else:
            # Polars correlation
            corr_df = self.df.native.select(cols).corr()
            # Implementation would need polars-specific logic
            pass
        return self

    # ------------------------------------------------------------------ #
    # Transformations
    # ------------------------------------------------------------------ #

    def polynomial_features(
        self,
        columns: list[str],
        degree: int = 2,
        interaction_only: bool = False,
    ) -> "FeatureEngineer":
        """Generate polynomial and interaction features."""
        from sklearn.preprocessing import PolynomialFeatures
        poly = PolynomialFeatures(degree=degree, interaction_only=interaction_only, include_bias=False)

        for col in columns:
            if not self._is_numeric(col):
                continue
            values = self._get_column_values(col).reshape(-1, 1)
            try:
                poly_features = poly.fit_transform(values)
                # Only add new features (skip original)
                for i in range(1, poly_features.shape[1]):
                    self._set_column_values(f"{col}_poly_{i}", poly_features[:, i])
            except Exception:
                pass
        return self

    def datetime_features(
        self,
        column: str,
        features: list[str] | None = None,
    ) -> "FeatureEngineer":
        """Extract datetime features."""
        if column not in self.df.columns:
            return self

        if features is None:
            features = ['year', 'month', 'day', 'dayofweek', 'quarter', 'is_weekend', 'hour']

        if self.df.engine == "pandas":
            dt = pd.to_datetime(self.df.native[column])
            for feat in features:
                if feat == 'year':
                    self.df.native[f"{column}_year"] = dt.dt.year
                elif feat == 'month':
                    self.df.native[f"{column}_month"] = dt.dt.month
                elif feat == 'day':
                    self.df.native[f"{column}_day"] = dt.dt.day
                elif feat == 'dayofweek':
                    self.df.native[f"{column}_dayofweek"] = dt.dt.dayofweek
                elif feat == 'quarter':
                    self.df.native[f"{column}_quarter"] = dt.dt.quarter
                elif feat == 'is_weekend':
                    self.df.native[f"{column}_is_weekend"] = (dt.dt.dayofweek >= 5).astype(int)
                elif feat == 'hour':
                    self.df.native[f"{column}_hour"] = dt.dt.hour
        else:
            import polars as pl
            dt = pl.col(column).dt
            for feat in features:
                if feat == 'year':
                    self.df = self.df.assign(**{f"{column}_year": dt.year()})
                elif feat == 'month':
                    self.df = self.df.assign(**{f"{column}_month": dt.month()})
                elif feat == 'day':
                    self.df = self.df.assign(**{f"{column}_day": dt.day()})
                elif feat == 'dayofweek':
                    self.df = self.df.assign(**{f"{column}_dayofweek": dt.weekday()})
                elif feat == 'quarter':
                    self.df = self.df.assign(**{f"{column}_quarter": dt.quarter()})
                elif feat == 'is_weekend':
                    self.df = self.df.assign(**{f"{column}_is_weekend": (dt.weekday() >= 5).cast(pl.Int8)})
                elif feat == 'hour':
                    self.df = self.df.assign(**{f"{column}_hour": dt.hour()})
        return self

    def interaction_features(
        self,
        column_pairs: list[tuple[str, str]],
        operations: list[str] | None = None,
    ) -> "FeatureEngineer":
        """Create interaction features between column pairs."""
        if operations is None:
            operations = ['multiply', 'divide', 'add', 'subtract']

        for col1, col2 in column_pairs:
            if col1 not in self.df.columns or col2 not in self.df.columns:
                continue
            if not (self._is_numeric(col1) and self._is_numeric(col2)):
                continue

            v1 = self._get_column_values(col1)
            v2 = self._get_column_values(col2)

            if 'multiply' in operations:
                self._set_column_values(f"{col1}_x_{col2}", v1 * v2)
            if 'divide' in operations:
                self._set_column_values(f"{col1}_div_{col2}", v1 / (v2 + 1e-8))
            if 'add' in operations:
                self._set_column_values(f"{col1}_plus_{col2}", v1 + v2)
            if 'subtract' in operations:
                self._set_column_values(f"{col1}_minus_{col2}", v1 - v2)
        return self

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _is_numeric(self, column: str) -> bool:
        dtype = self.df.dtypes.get(column, "")
        return any(t in dtype.lower() for t in ["int", "float", "numeric", "double"])

    def _get_features(self, columns: list[str]) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[columns].to_numpy(dtype=float)
        return self.df.native.select(columns).to_numpy()

    def _get_target_values(self, target: str) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[target].to_numpy(dtype=float)
        return self.df.native[target].to_numpy()

    def _get_column_values(self, column: str) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[column].to_numpy(dtype=float)
        return self.df.native[column].to_numpy()

    def _set_column_values(self, column: str, values: np.ndarray) -> None:
        if self.df.engine == "pandas":
            self.df.native[column] = values
        else:
            import polars as pl
            self.df = self.df.assign(**{column: pl.Series(values)})

    def get_dataframe(self) -> DataFrameWrapper:
        """Return the engineered DataFrame."""
        return self.df