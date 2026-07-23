"""Python Engine - Main Facade.

Orchestrates all analytical capabilities through a single unified interface.
"""

from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from app.core.logging import get_logger
from app.python_engine.dataframe_manager import load_dataframe
from app.python_engine.execution import (
    ExecutionConfig,
    ExecutionEngine,
    create_default_executors,
)
from app.python_engine.types import (
    AnalysisRequest,
    AnalysisResult,
    AnalysisType,
)

logger = get_logger(__name__)


class PythonEngine:
    """Main entry point for all Python analytics capabilities.

    Provides a unified interface for:
    - Data cleaning and profiling
    - Statistical analysis
    - Correlation and regression
    - Forecasting and time series
    - Clustering and anomaly detection
    - Hypothesis testing
    - Feature engineering
    - Business recommendations
    """

    def __init__(
        self,
        *,
        config: ExecutionConfig | None = None,
        executors: dict | None = None,
    ) -> None:
        self._execution_engine = ExecutionEngine(
            config=config,
            analysis_executors=executors or create_default_executors(),
        )
        logger.info("python_engine.initialized")

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """Execute an analysis request.

        This is the main entry point for all analytics operations.
        """
        request_id = str(uuid.uuid4())[:8]
        logger.info("python_engine.analyze", request_id=request_id, type=request.analysis_type.value)

        result = await self._execution_engine.execute(request)

        logger.info(
            "python_engine.complete",
            request_id=request_id,
            status=result.status.value,
            execution_ms=result.execution_ms,
        )
        return result

    async def analyze_streaming(
        self, request: AnalysisRequest
    ) -> AsyncGenerator[AnalysisResult, None]:
        """Execute with streaming partial results."""
        async for result in self._execution_engine.execute_streaming(request):
            yield result

    # ------------------------------------------------------------------ #
    # Convenience Methods
    # ------------------------------------------------------------------ #

    async def clean_data(
        self,
        data_source: str,
        organization_id: UUID,
        rules: list[dict[str, Any]],
        **kwargs: Any,
    ) -> AnalysisResult:
        """Clean data with specified rules."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.DATA_CLEANING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"rules": rules},
            **kwargs,
        ))

    async def profile_data(
        self,
        data_source: str,
        organization_id: UUID,
        sample_size: int | None = None,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Generate data quality profile."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.PROFILING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"sample_size": sample_size},
            **kwargs,
        ))

    async def compute_statistics(
        self,
        data_source: str,
        organization_id: UUID,
        columns: list[str] | None = None,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Compute descriptive statistics."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.STATISTICS,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"columns": columns},
            **kwargs,
        ))

    async def compute_correlation(
        self,
        data_source: str,
        organization_id: UUID,
        method: str = "pearson",
        columns: list[str] | None = None,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Compute correlation matrix."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.CORRELATION,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"method": method, "columns": columns},
            **kwargs,
        ))

    async def run_regression(
        self,
        data_source: str,
        organization_id: UUID,
        target: str,
        features: list[str],
        regression_type: str = "linear",
        **kwargs: Any,
    ) -> AnalysisResult:
        """Run regression analysis."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.REGRESSION,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"target": target, "features": features, "regression_type": regression_type},
            **kwargs,
        ))

    async def forecast(
        self,
        data_source: str,
        organization_id: UUID,
        target: str,
        time_column: str,
        horizon: int = 10,
        method: str = "arima",
        **kwargs: Any,
    ) -> AnalysisResult:
        """Generate forecasts."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.FORECASTING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"target": target, "time_column": time_column, "horizon": horizon, "method": method},
            **kwargs,
        ))

    async def cluster(
        self,
        data_source: str,
        organization_id: UUID,
        features: list[str],
        method: str = "kmeans",
        n_clusters: int | None = None,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Perform clustering."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.CLUSTERING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"features": features, "method": method, "n_clusters": n_clusters},
            **kwargs,
        ))

    async def detect_anomalies(
        self,
        data_source: str,
        organization_id: UUID,
        features: list[str],
        method: str = "isolation_forest",
        **kwargs: Any,
    ) -> AnalysisResult:
        """Detect anomalies."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.ANOMALY_DETECTION,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"features": features, "method": method},
            **kwargs,
        ))

    async def analyze_time_series(
        self,
        data_source: str,
        organization_id: UUID,
        target: str,
        time_column: str,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Analyze time series."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.TIME_SERIES,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"target": target, "time_column": time_column},
            **kwargs,
        ))

    async def test_hypothesis(
        self,
        data_source: str,
        organization_id: UUID,
        test_type: str,
        columns: list[str],
        **kwargs: Any,
    ) -> AnalysisResult:
        """Run hypothesis test."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.HYPOTHESIS_TESTING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"test_type": test_type, "columns": columns},
            **kwargs,
        ))

    async def engineer_features(
        self,
        data_source: str,
        organization_id: UUID,
        operations: list[dict[str, Any]],
        **kwargs: Any,
    ) -> AnalysisResult:
        """Apply feature engineering."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.FEATURE_ENGINEERING,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"operations": operations},
            **kwargs,
        ))

    async def generate_recommendations(
        self,
        data_source: str,
        organization_id: UUID,
        analysis_results: dict[str, Any],
        context: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> AnalysisResult:
        """Generate business recommendations."""
        return await self.analyze(AnalysisRequest(
            analysis_type=AnalysisType.RECOMMENDATION,
            data_source=data_source,
            organization_id=organization_id,
            parameters={"analysis_results": analysis_results, "context": context},
            **kwargs,
        ))

    # ------------------------------------------------------------------ #
    # Health & Status
    # ------------------------------------------------------------------ #

    async def health_check(self) -> dict[str, Any]:
        """Health check for the engine."""
        return {
            "status": "healthy",
            "running_executions": len(self._execution_engine._running),
            "executors_registered": len(self._execution_engine._executors),
        }

    def get_execution_status(self, request_id: str) -> AnalysisStatus | None:
        """Get status of a running execution."""
        return self._execution_engine.get_status(request_id)

    async def cancel_execution(self, request_id: str) -> bool:
        """Cancel a running execution."""
        return await self._execution_engine.cancel(request_id)


# -------------------------------------------------------------------------- #
# Singleton
# -------------------------------------------------------------------------- #

_engine_singleton: "PythonEngine | None" = None


def get_python_engine() -> PythonEngine:
    """Return the process-wide PythonEngine instance."""
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = PythonEngine()
    return _engine_singleton