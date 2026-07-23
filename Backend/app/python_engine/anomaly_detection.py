"""Anomaly Detection Module.

Supports:
- Isolation Forest
- Z-Score
- Modified Z-Score
- IQR Method
- Local Outlier Factor
- Elliptic Envelope

Generates business-friendly explanations.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.covariance import EllipticEnvelope

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    AnomalyMethod,
    AnomalyResult,
)


class AnomalyDetector:
    """Multi-method anomaly detection with business explanations."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def detect(
        self,
        features: list[str],
        method: AnomalyMethod = AnomalyMethod.ISOLATION_FOREST,
        threshold: float | None = None,
        **kwargs: Any,
    ) -> AnomalyResult:
        """Detect anomalies in selected features."""
        missing = [f for f in features if f not in self.df.columns]
        if missing:
            raise ValueError(f"Feature columns not found: {missing}")

        # Get numeric data
        X = self._get_features(features)
        X_clean = self._clean_data(X)

        # Run detection
        if method == AnomalyMethod.ISOLATION_FOREST:
            scores, preds = self._isolation_forest(X_clean, **kwargs)
        elif method == AnomalyMethod.Z_SCORE:
            scores, preds = self._z_score(X_clean, threshold or 3.0)
        elif method == AnomalyMethod.MODIFIED_Z_SCORE:
            scores, preds = self._modified_z_score(X_clean, threshold or 3.5)
        elif method == AnomalyMethod.IQR:
            scores, preds = self._iqr(X_clean, threshold or 1.5)
        elif method == AnomalyMethod.LOCAL_OUTLIER_FACTOR:
            scores, preds = self._lof(X_clean, **kwargs)
        elif method == AnomalyMethod.ELLIPTIC_ENVELOPE:
            scores, preds = self._elliptic_envelope(X_clean, **kwargs)
        else:
            raise ValueError(f"Unsupported anomaly method: {method}")

        # Map back to original indices
        anomaly_indices = np.where(preds == -1)[0].tolist()
        anomaly_scores = scores[anomaly_indices].tolist()

        # Identify affected columns
        affected_cols = self._identify_affected_columns(X, anomaly_indices)

        # Generate explanation
        explanation = self._generate_explanation(
            method, len(anomaly_indices), len(X), features, affected_cols
        )

        return AnomalyResult(
            method=method,
            anomaly_indices=anomaly_indices,
            anomaly_scores=anomaly_scores,
            n_anomalies=len(anomaly_indices),
            anomaly_pct=len(anomaly_indices) / len(X) * 100,
            threshold=threshold,
            explanation=explanation,
            affected_columns=affected_cols,
        )

    # ------------------------------------------------------------------ #
    # Detection Methods
    # ------------------------------------------------------------------ #

    def _isolation_forest(self, X: np.ndarray, **kwargs: Any):
        contamination = kwargs.get('contamination', 0.1)
        model = IsolationForest(contamination=contamination, random_state=42, **kwargs)
        model.fit(X)
        scores = -model.score_samples(X)  # Higher = more anomalous
        preds = model.predict(X)  # 1 = normal, -1 = anomaly
        return scores, preds

    def _z_score(self, X: np.ndarray, threshold: float):
        z_scores = np.abs(stats.zscore(X, axis=0, nan_policy='omit'))
        max_z = np.nanmax(z_scores, axis=1)
        scores = max_z
        preds = np.where(max_z > threshold, -1, 1)
        return scores, preds

    def _modified_z_score(self, X: np.ndarray, threshold: float):
        median = np.median(X, axis=0)
        mad = np.median(np.abs(X - median), axis=0)
        mad[mad == 0] = 1e-8
        modified_z = 0.6745 * (X - median) / mad
        max_modified_z = np.nanmax(np.abs(modified_z), axis=1)
        scores = max_modified_z
        preds = np.where(max_modified_z > threshold, -1, 1)
        return scores, preds

    def _iqr(self, X: np.ndarray, multiplier: float):
        q1 = np.percentile(X, 25, axis=0)
        q3 = np.percentile(X, 75, axis=0)
        iqr = q3 - q1
        iqr[iqr == 0] = 1e-8
        lower = q1 - multiplier * iqr
        upper = q3 + multiplier * iqr
        outlier_mask = np.any((X < lower) | (X > upper), axis=1)
        # Score as distance from nearest boundary
        dist_lower = np.maximum(lower - X, 0)
        dist_upper = np.maximum(X - upper, 0)
        scores = np.max(dist_lower + dist_upper, axis=1)
        preds = np.where(outlier_mask, -1, 1)
        return scores, preds

    def _lof(self, X: np.ndarray, **kwargs: Any):
        n_neighbors = kwargs.get('n_neighbors', 20)
        contamination = kwargs.get('contamination', 0.1)
        model = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination, **kwargs)
        preds = model.fit_predict(X)
        scores = -model.negative_outlier_factor_
        return scores, preds

    def _elliptic_envelope(self, X: np.ndarray, **kwargs: Any):
        contamination = kwargs.get('contamination', 0.1)
        model = EllipticEnvelope(contamination=contamination, random_state=42, **kwargs)
        model.fit(X)
        scores = -model.score_samples(X)
        preds = model.predict(X)
        return scores, preds

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _get_features(self, features: list[str]) -> np.ndarray:
        """Get feature matrix."""
        if self.df.engine == "pandas":
            return self.df.native[features].to_numpy(dtype=float)
        return self.df.native.select(features).to_numpy()

    def _clean_data(self, X: np.ndarray) -> np.ndarray:
        """Remove rows with NaN/inf."""
        mask = np.all(np.isfinite(X), axis=1)
        return X[mask]

    def _identify_affected_columns(
        self, X: np.ndarray, anomaly_indices: list[int]
    ) -> list[str]:
        """Identify which columns contribute most to anomalies."""
        if not anomaly_indices:
            return []

        anomaly_data = X[anomaly_indices]
        normal_data = np.delete(X, anomaly_indices, axis=0)

        if len(normal_data) == 0:
            return []

        # Compare means
        anomaly_means = np.mean(anomaly_data, axis=0)
        normal_means = np.mean(normal_data, axis=0)
        normal_stds = np.std(normal_data, axis=0) + 1e-8

        # Z-score of anomaly means vs normal
        z_scores = np.abs((anomaly_means - normal_means) / (normal_stds + 1e-8))

        # Top contributing columns
        top_indices = np.argsort(z_scores)[-3:][::-1]
        return [f"col_{i}" for i in top_indices if z_scores[i] > 1.0]

    def _generate_explanation(
        self,
        method: str,
        n_anomalies: int,
        total: int,
        features: list[str],
        affected_cols: list[str],
    ) -> str:
        pct = n_anomalies / total * 100
        parts = [
            f"Detected {n_anomalies} anomalies ({pct:.1f}% of {total} records) "
            f"using {method.replace('_', ' ').title()}."
        ]

        if affected_cols:
            parts.append(f"Primary affected features: {', '.join(affected_cols)}.")

        if pct > 5:
            parts.append("High anomaly rate - consider investigating data quality or fraud.")
        elif pct > 1:
            parts.append("Moderate anomaly rate - review flagged records.")
        else:
            parts.append("Low anomaly rate - likely normal outliers.")

        return " ".join(parts)