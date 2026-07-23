"""Execution Engine - async execution, retries, timeouts, streaming.

Orchestrates the execution of analysis pipelines with proper error handling,
resource management, and observability.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Callable

from app.core.exceptions import ToolExecutionError, ValidationError
from app.core.logging import get_logger
from app.python_engine.types import (
    AnalysisRequest,
    AnalysisResult,
    AnalysisStatus,
    AnalysisType,
)

logger = get_logger(__name__)


class ExecutionMode(str, Enum):
    """Execution modes for the engine."""

    SYNC = "sync"
    ASYNC = "async"
    STREAMING = "streaming"


@dataclass
class ExecutionConfig:
    """Configuration for analysis execution."""

    mode: ExecutionMode = ExecutionMode.ASYNC
    timeout_seconds: float = 300.0
    max_retries: int = 2
    retry_backoff: float = 1.5
    memory_limit_mb: int | None = None
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600
    stream_chunk_size: int = 1000


@dataclass
class ExecutionContext:
    """Runtime context for an execution."""

    request_id: str
    request: AnalysisRequest
    config: ExecutionConfig
    start_time: float = field(default_factory=time.perf_counter)
    attempt: int = 0
    status: AnalysisStatus = AnalysisStatus.PENDING
    partial_results: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class ExecutionEngine:
    """Async execution engine for analytical pipelines."""

    def __init__(
        self,
        config: ExecutionConfig | None = None,
        analysis_executors: dict[AnalysisType, Callable] | None = None,
    ) -> None:
        self.config = config or ExecutionConfig()
        self._executors = analysis_executors or {}
        self._running: dict[str, ExecutionContext] = {}
        self._semaphore = asyncio.Semaphore(10)  # Max concurrent executions

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def execute(self, request: AnalysisRequest) -> AnalysisResult:
        """Execute an analysis request with full lifecycle management."""
        request_id = str(uuid.uuid4())[:8]
        ctx = ExecutionContext(
            request_id=request_id,
            request=request,
            config=self.config,
        )

        self._running[request_id] = ctx

        try:
            return await self._execute_with_retries(ctx)
        except Exception as exc:  # noqa: BLE001
            logger.error("execution.failed", request_id=request_id, error=str(exc))
            return self._build_error_result(request, request_id, str(exc))
        finally:
            self._running.pop(request_id, None)

    async def execute_streaming(
        self, request: AnalysisRequest
    ) -> AsyncGenerator[AnalysisResult, None]:
        """Execute with streaming partial results."""
        request_id = str(uuid.uuid4())[:8]
        ctx = ExecutionContext(
            request_id=request_id,
            request=request,
            config=self.config,
        )

        self._running[request_id] = ctx

        try:
            # Yield initial status
            yield AnalysisResult(
                analysis_type=request.analysis_type,
                status=AnalysisStatus.RUNNING,
                execution_ms=0,
                query_id=request_id,
            )

            # Execute with streaming updates
            async for partial in self._execute_streaming(ctx):
                yield partial

        except Exception as exc:  # noqa: BLE001
            yield self._build_error_result(request, request_id, str(exc))
        finally:
            self._running.pop(request_id, None)

    async def cancel(self, request_id: str) -> bool:
        """Cancel a running execution."""
        if request_id in self._running:
            self._running[request_id].status = AnalysisStatus.CANCELLED
            return True
        return False

    def get_status(self, request_id: str) -> AnalysisStatus | None:
        """Get execution status."""
        ctx = self._running.get(request_id)
        return ctx.status if ctx else None

    # ------------------------------------------------------------------ #
    # Internal Execution
    # ------------------------------------------------------------------ #

    async def _execute_with_retries(self, ctx: ExecutionContext) -> AnalysisResult:
        """Execute with retry logic."""
        last_error = None

        for attempt in range(ctx.config.max_retries + 1):
            ctx.attempt = attempt
            ctx.status = AnalysisStatus.RUNNING

            try:
                async with self._semaphore:
                    result = await self._execute_single(ctx)

                if ctx.status == AnalysisStatus.CANCELLED:
                    return AnalysisResult(
                        analysis_type=ctx.request.analysis_type,
                        status=AnalysisStatus.CANCELLED,
                        execution_ms=self._elapsed_ms(ctx),
                        query_id=ctx.request_id,
                        error="Execution cancelled",
                    )

                result.execution_ms = self._elapsed_ms(ctx)
                result.query_id = ctx.request_id
                return result

            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning(
                    "execution.attempt_failed",
                    request_id=ctx.request_id,
                    attempt=attempt + 1,
                    error=str(exc),
                )

                if attempt < ctx.config.max_retries:
                    backoff = ctx.config.retry_backoff ** attempt
                    await asyncio.sleep(backoff)
                else:
                    break

        # All retries exhausted
        logger.error("execution.exhausted", request_id=ctx.request_id, error=str(last_error))
        return self._build_error_result(ctx.request, ctx.request_id, str(last_error))

    async def _execute_single(self, ctx: ExecutionContext) -> AnalysisResult:
        """Execute a single analysis attempt."""
        request = ctx.request
        analysis_type = request.analysis_type

        # Get executor
        executor = self._executors.get(analysis_type)
        if executor is None:
            raise ValidationError(
                f"No executor registered for analysis type: {analysis_type}",
                details={"analysis_type": analysis_type.value},
            )

        # Check cache
        if ctx.config.enable_caching and request.cache_ttl_seconds:
            cached = await self._check_cache(request)
            if cached:
                logger.info("execution.cache_hit", request_id=ctx.request_id)
                cached.cached = True
                return cached

        # Execute analysis
        ctx.status = AnalysisStatus.RUNNING
        result = await executor(request, ctx)

        # Cache result
        if ctx.config.enable_caching and request.cache_ttl_seconds:
            await self._store_cache(request, result, request.cache_ttl_seconds)

        return result

    async def _execute_streaming(
        self, ctx: ExecutionContext
    ) -> AsyncGenerator[AnalysisResult, None]:
        """Execute with streaming partial results."""
        # For now, just yield final result
        result = await self._execute_single(ctx)
        yield result

    # ------------------------------------------------------------------ #
    # Cache (placeholder - integrate with QueryCache)
    # ------------------------------------------------------------------ #

    async def _check_cache(self, request: AnalysisRequest) -> AnalysisResult | None:
        """Check cache for existing result."""
        # Integrate with QueryCache
        return None

    async def _store_cache(self, request: AnalysisRequest, result: AnalysisResult, ttl: int) -> None:
        """Store result in cache."""
        # Integrate with QueryCache
        pass

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _elapsed_ms(self, ctx: ExecutionContext) -> float:
        return round((time.perf_counter() - ctx.start_time) * 1000, 2)

    def _build_error_result(self, request: AnalysisRequest, request_id: str, error: str) -> AnalysisResult:
        return AnalysisResult(
            analysis_type=request.analysis_type,
            status=AnalysisStatus.FAILED,
            execution_ms=0,
            query_id=request_id,
            error=error,
        )


# -------------------------------------------------------------------------- #
# Default Executors Registry
# -------------------------------------------------------------------------- #


def create_default_executors() -> dict[AnalysisType, Callable]:
    """Create default executor functions for each analysis type."""
    return {
        AnalysisType.DATA_CLEANING: _exec_data_cleaning,
        AnalysisType.PROFILING: _exec_profiling,
        AnalysisType.STATISTICS: _exec_statistics,
        AnalysisType.CORRELATION: _exec_correlation,
        AnalysisType.REGRESSION: _exec_regression,
        AnalysisType.FORECASTING: _exec_forecasting,
        AnalysisType.CLUSTERING: _exec_clustering,
        AnalysisType.ANOMALY_DETECTION: _exec_anomaly_detection,
        AnalysisType.TIME_SERIES: _exec_time_series,
        AnalysisType.HYPOTHESIS_TESTING: _exec_hypothesis_testing,
        AnalysisType.FEATURE_ENGINEERING: _exec_feature_engineering,
        AnalysisType.RECOMMENDATION: _exec_recommendation,
    }


# ------------------------------------------------------------------ #
# Placeholder Executors (implement actual logic)
# ------------------------------------------------------------------ #

async def _exec_data_cleaning(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.data_cleaning import DataCleaner
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    cleaner = DataCleaner(df)

    for rule in request.parameters.get("rules", []):
        getattr(cleaner, rule["action"])(**rule.get("params", {}))

    result = cleaner.build()
    return AnalysisResult(
        analysis_type=AnalysisType.DATA_CLEANING,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_profiling(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.profiling import DataProfiler
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    profiler = DataProfiler(df)
    report = profiler.profile()
    return AnalysisResult(
        analysis_type=AnalysisType.PROFILING,
        status=AnalysisStatus.COMPLETED,
        data={"report": report.__dict__},
    )


async def _exec_statistics(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.statistics import StatisticsEngine
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    stats_engine = StatisticsEngine(df)
    results = stats_engine.describe_all_numeric()
    return AnalysisResult(
        analysis_type=AnalysisType.STATISTICS,
        status=AnalysisStatus.COMPLETED,
        data={k: v.__dict__ for k, v in results.items()},
    )


async def _exec_correlation(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.correlation import CorrelationEngine
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    corr_engine = CorrelationEngine(df)
    result = corr_engine.compute()
    return AnalysisResult(
        analysis_type=AnalysisType.CORRELATION,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_regression(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.regression import RegressionAnalyzer
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    reg = RegressionAnalyzer(df)
    result = df.regress(
        target=request.parameters.get("target"),
        features=request.parameters.get("features", []),
        regression_type=request.parameters.get("regression_type", "linear"),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.REGRESSION,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_forecasting(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.forecasting import ForecastingEngine
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    engine = ForecastingEngine(df)
    result = engine.forecast(
        target=request.parameters.get("target"),
        time_column=request.parameters.get("time_column"),
        method=request.parameters.get("method", "arima"),
        horizon=request.parameters.get("horizon", 10),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.FORECASTING,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_clustering(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.clustering import ClusteringEngine
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    engine = ClusteringEngine(df)
    result = engine.cluster(
        features=request.parameters.get("features", []),
        method=request.parameters.get("method", "kmeans"),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.CLUSTERING,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_anomaly_detection(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.anomaly_detection import AnomalyDetector
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    detector = AnomalyDetector(df)
    result = detector.detect(
        features=request.parameters.get("features", []),
        method=request.parameters.get("method", "isolation_forest"),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.ANOMALY_DETECTION,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_time_series(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.time_series import TimeSeriesAnalyzer
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    analyzer = TimeSeriesAnalyzer(df)
    result = analyzer.analyze(
        target=request.parameters.get("target"),
        time_column=request.parameters.get("time_column"),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.TIME_SERIES,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_hypothesis_testing(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.hypothesis_testing import HypothesisTester
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    tester = HypothesisTester(df)
    result = tester.test(
        test_type=request.parameters.get("test_type"),
        columns=request.parameters.get("columns", []),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.HYPOTHESIS_TESTING,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )


async def _exec_feature_engineering(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.feature_engineering import FeatureEngineer
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    engineer = FeatureEngineer(df)

    # Apply transformations from parameters
    ops = request.parameters.get("operations", [])
    for op in ops:
        getattr(engineer, op["method"])(**op.get("params", {}))

    result_df = engineer.get_dataframe()
    return AnalysisResult(
        analysis_type=AnalysisType.FEATURE_ENGINEERING,
        status=AnalysisStatus.COMPLETED,
        data={"columns": result_df.columns, "shape": result_df.shape},
    )


async def _exec_recommendation(request: AnalysisRequest, ctx: ExecutionContext) -> AnalysisResult:
    from app.python_engine.recommendation_engine import RecommendationEngine
    from app.python_engine.dataframe_manager import load_dataframe

    df = load_dataframe(request.data_source)
    engine = RecommendationEngine(df)
    result = engine.generate(
        analysis_results=request.parameters.get("analysis_results", {}),
        context=request.parameters.get("context"),
    )
    return AnalysisResult(
        analysis_type=AnalysisType.RECOMMENDATION,
        status=AnalysisStatus.COMPLETED,
        data=result.__dict__,
    )