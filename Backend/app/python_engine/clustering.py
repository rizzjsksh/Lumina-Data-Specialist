"""Clustering Module.

Supports:
- K-Means
- DBSCAN
- Hierarchical Clustering
- Gaussian Mixture Models

Generates customer segments with business labels.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster, dendrogram
from scipy.spatial.distance import pdist
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    calinski_harabasz_score,
)

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    ClusteringMethod,
    ClusterProfile,
    ClusteringResult,
)


class ClusteringEngine:
    """Customer segmentation and clustering engine."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def cluster(
        self,
        features: list[str],
        method: ClusteringMethod = ClusteringMethod.KMEANS,
        n_clusters: int | None = None,
        scale: bool = True,
        **kwargs: Any,
    ) -> ClusteringResult:
        """Perform clustering on selected features."""
        missing = [f for f in features if f not in self.df.columns]
        if missing:
            raise ValueError(f"Feature columns not found: {missing}")

        # Prepare data
        X = self._get_features(features)
        if scale:
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
        else:
            X_scaled = X

        # Determine n_clusters if not provided
        if n_clusters is None and method != ClusteringMethod.DBSCAN:
            n_clusters = self._suggest_n_clusters(X_scaled)

        # Run clustering
        if method == ClusteringMethod.KMEANS:
            labels, model = self._kmeans(X_scaled, n_clusters, **kwargs)
        elif method == ClusteringMethod.DBSCAN:
            labels, model = self._dbscan(X_scaled, **kwargs)
            n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        elif method == ClusteringMethod.HIERARCHICAL:
            labels, model = self._hierarchical(X_scaled, n_clusters, **kwargs)
        elif method == ClusteringMethod.GAUSSIAN_MIXTURE:
            labels, model = self._gmm(X_scaled, n_clusters, **kwargs)
        else:
            raise ValueError(f"Unsupported clustering method: {method}")

        # Build profiles
        profiles = self._build_profiles(X, features, labels, n_clusters)
        business_segments = self._generate_business_segments(profiles, features)

        # Quality metrics
        silhouette = silhouette_score(X_scaled, labels) if n_clusters > 1 else None
        db_score = davies_bouldin_score(X_scaled, labels) if n_clusters > 1 else None
        ch_score = calinski_harabasz_score(X_scaled, labels) if n_clusters > 1 else None

        return ClusteringResult(
            method=method,
            n_clusters=n_clusters,
            cluster_labels=labels.tolist(),
            profiles=profiles,
            silhouette_score=float(silhouette) if silhouette else None,
            davies_bouldin_score=float(db_score) if db_score else None,
            calinski_harabasz_score=float(ch_score) if ch_score else None,
            business_segments=business_segments,
        )

    # ------------------------------------------------------------------ #
    # Clustering Algorithms
    # ------------------------------------------------------------------ #

    def _kmeans(self, X: np.ndarray, n_clusters: int, **kwargs: Any):
        model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10, **kwargs)
        labels = model.fit_predict(X)
        return labels, model

    def _dbscan(self, X: np.ndarray, **kwargs: Any):
        eps = kwargs.get('eps', 0.5)
        min_samples = kwargs.get('min_samples', 5)
        model = DBSCAN(eps=eps, min_samples=min_samples, **kwargs)
        labels = model.fit_predict(X)
        return labels, model

    def _hierarchical(self, X: np.ndarray, n_clusters: int, **kwargs: Any):
        linkage_type = kwargs.get('linkage', 'ward')
        model = AgglomerativeClustering(
            n_clusters=n_clusters,
            linkage=linkage_type,
            **{k: v for k, v in kwargs.items() if k != 'linkage'}
        )
        labels = model.fit_predict(X)
        return labels, model

    def _gmm(self, X: np.ndarray, n_clusters: int, **kwargs: Any):
        model = GaussianMixture(n_components=n_clusters, random_state=42, **kwargs)
        labels = model.fit_predict(X)
        return labels, model

    # ------------------------------------------------------------------ #
    # Cluster Profiling
    # ------------------------------------------------------------------ #

    def _build_profiles(
        self, X: np.ndarray, features: list[str], labels: np.ndarray, n_clusters: int
    ) -> list[ClusterProfile]:
        profiles = []
        for cluster_id in range(n_clusters):
            if cluster_id == -1:
                continue  # Skip noise in DBSCAN
            mask = labels == cluster_id
            cluster_data = X[mask]

            if len(cluster_data) == 0:
                continue

            centroid = np.mean(cluster_data, axis=0)
            characteristics = {}
            for i, feat in enumerate(features):
                values = X[mask, i]
                characteristics[feat] = {
                    'mean': float(np.mean(values)),
                    'std': float(np.std(values)),
                    'min': float(np.min(values)),
                    'max': float(np.max(values)),
                    'median': float(np.median(values)),
                }

            # Generate business label
            business_label = self._generate_business_label(characteristics, features)

            profiles.append(ClusterProfile(
                cluster_id=cluster_id,
                size=int(np.sum(mask)),
                size_pct=float(np.sum(mask) / len(X) * 100),
                centroid=dict(zip(features, centroid.tolist())),
                characteristics=characteristics,
                business_label=business_label,
            ))
        return profiles

    def _generate_business_segments(
        self, profiles: list[ClusterProfile], features: list[str]
    ) -> list[dict[str, Any]]:
        """Generate business-friendly segment descriptions."""
        segments = []
        for p in profiles:
            # Determine segment type based on characteristics
            segment_type = self._classify_segment(p.characteristics, features)
            segments.append({
                'segment_id': p.cluster_id,
                'label': p.business_label or f"Segment {p.cluster_id}",
                'size': p.size,
                'size_pct': p.size_pct,
                'type': segment_type,
                'key_characteristics': self._summarize_characteristics(p.characteristics),
            })
        return segments

    def _classify_segment(self, characteristics: dict[str, Any], features: list[str]) -> str:
        """Classify segment based on characteristics."""
        # Simple rule-based classification
        means = {k: v['mean'] for k, v in characteristics.items()}

        # Check for high-value segments
        revenue_keys = [k for k in features if any(x in k.lower() for x in ['revenue', 'sales', 'amount', 'value', 'spend'])]
        if revenue_keys and np.mean([means[k] for k in revenue_keys if k in means]) > np.percentile([v['mean'] for v in characteristics.values()], 75):
            return "High Value"

        freq_keys = [k for k in features if any(x in k.lower() for x in ['frequency', 'count', 'orders', 'visits'])]
        if freq_keys and np.mean([means[k] for k in freq_keys if k in means]) > np.percentile([v['mean'] for v in characteristics.values()], 75):
            return "High Frequency"

        return "Standard"

    def _summarize_characteristics(self, characteristics: dict[str, Any]) -> list[str]:
        """Create human-readable summary of cluster characteristics."""
        summaries = []
        for feat, stats in characteristics.items():
            summaries.append(f"{feat}: avg={stats['mean']:.2f}, range=[{stats['min']:.2f}, {stats['max']:.2f}]")
        return summaries[:5]  # Top 5

    def _generate_business_label(self, characteristics: dict[str, Any], features: list[str]) -> str:
        """Generate human-readable business label."""
        # Simple heuristic - find the most distinctive feature
        if not characteristics:
            return "Unknown Segment"

        # Find feature with highest relative mean
        rel_scores = {}
        for feat, stats in characteristics.items():
            if stats['mean'] != 0:
                rel_scores[feat] = stats['mean'] / (stats['std'] + 1e-8)

        if rel_scores:
            top_feat = max(rel_scores, key=rel_scores.get)
            return f"High {top_feat.replace('_', ' ').title()}"
        return "Standard Segment"

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _get_features(self, features: list[str]) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[features].to_numpy(dtype=float)
        return self.df.native.select(features).to_numpy()

    def _suggest_n_clusters(self, X: np.ndarray) -> int:
        """Suggest optimal number of clusters using elbow method."""
        max_k = min(10, X.shape[0] // 5)
        if max_k < 2:
            return 2

        inertias = []
        for k in range(2, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=5)
            kmeans.fit(X)
            inertias.append(kmeans.inertia_)

        # Elbow detection (simple)
        diffs = np.diff(inertias)
        diffs2 = np.diff(diffs)
        elbow = np.argmax(diffs2) + 2  # +2 because of double diff
        return min(max(elbow, 2), max_k)

    def _summarize_characteristics(self, characteristics: dict[str, Any]) -> list[str]:
        return [
            f"{k}: mean={v['mean']:.2f}, std={v['std']:.2f}"
            for k, v in list(characteristics.items())[:5]
        ]