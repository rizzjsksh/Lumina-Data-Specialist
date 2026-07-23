"""Core types for the Python Analytics Engine.

These dataclasses and Pydantic models form the contract between all
analysis modules and the PythonEngine facade.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------------------------------- #
# Execution & Result Types
# --------------------------------------------------------------------------- #


class AnalysisType(str, Enum):
    """Types of analysis the engine can perform."""

    DATA_CLEANING = "data_cleaning"
    PROFILING = "profiling"
    STATISTICS = "statistics"
    CORRELATION = "correlation"
    REGRESSION = "regression"
    FORECASTING = "forecasting"
    CLUSTERING = "clustering"
    ANOMALY_DETECTION = "anomaly_detection"
    TIME_SERIES = "time_series"
    HYPOTHESIS_TESTING = "hypothesis_testing"
    FEATURE_ENGINEERING = "feature_engineering"
    RECOMMENDATION = "recommendation"


class AnalysisStatus(str, Enum):
    """Execution status of an analysis."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ConfidenceLevel(float, Enum):
    """Statistical confidence levels."""

    LOW = 0.90
    MEDIUM = 0.95
    HIGH = 0.99


# --------------------------------------------------------------------------- #
# Data Cleaning Types
# --------------------------------------------------------------------------- #


class MissingValueStrategy(str, Enum):
    """Strategies for handling missing values."""

    DROP = "drop"
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    CONSTANT = "constant"
    FORWARD_FILL = "ffill"
    BACKWARD_FILL = "bfill"
    INTERPOLATE = "interpolate"


class OutlierMethod(str, Enum):
    """Methods for detecting outliers."""

    Z_SCORE = "z_score"
    IQR = "iqr"
    ISOLATION_FOREST = "isolation_forest"
    MODIFIED_Z_SCORE = "modified_z_score"


class NormalizationMethod(str, Enum):
    """Normalization/standardization methods."""

    MIN_MAX = "min_max"
    Z_SCORE = "z_score"
    ROBUST = "robust"
    MAX_ABS = "max_abs"
    LOG = "log"
    BOX_COX = "box_cox"
    YEO_JOHNSON = "yeo_johnson"


@dataclass
class CleaningRule:
    """A single data cleaning rule."""

    column: str
    action: str  # "drop", "fill", "convert", "normalize", "remove_outliers"
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class CleaningResult:
    """Result of data cleaning operation."""

    original_rows: int
    cleaned_rows: int
    removed_rows: int
    rules_applied: list[CleaningRule]
    columns_modified: list[str]
    quality_improvement: float  # 0-1


# --------------------------------------------------------------------------- #
# Profiling Types
# --------------------------------------------------------------------------- #


@dataclass
class ColumnProfile:
    """Profile of a single column."""

    name: str
    dtype: str
    nullable: bool
    null_count: int
    null_pct: float
    unique_count: int
    unique_pct: float
    memory_usage: int
    # Numeric stats
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    min_val: float | None = None
    max_val: float | None = None
    percentiles: dict[int, float] = field(default_factory=dict)
    # Categorical stats
    top_values: list[tuple[Any, int]] = field(default_factory=list)
    # Quality flags
    is_constant: bool = False
    is_unique: bool = False
    has_outliers: bool = False
    outlier_count: int = 0
    skewness: float | None = None
    kurtosis: float | None = None


@dataclass
class DataQualityReport:
    """Complete data quality assessment."""

    total_rows: int
    total_columns: int
    memory_usage_mb: float
    column_profiles: list[ColumnProfile]
    duplicate_rows: int
    duplicate_pct: float
    quality_score: float  # 0-100
    issues: list[dict[str, Any]] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Statistics Types
# --------------------------------------------------------------------------- #


@dataclass
class DescriptiveStats:
    """Descriptive statistics for a numeric column."""

    count: int
    mean: float
    median: float
    mode: list[float]
    variance: float
    std: float
    min_val: float
    max_val: float
    range_val: float
    percentiles: dict[int, float]
    skewness: float
    kurtosis: float
    cv: float  # coefficient of variation
    mad: float  # median absolute deviation


@dataclass
class ConfidenceInterval:
    """Confidence interval for a statistic."""

    lower: float
    upper: float
    confidence_level: float
    statistic: str
    estimate: float


# --------------------------------------------------------------------------- #
# Correlation Types
# --------------------------------------------------------------------------- #


class CorrelationMethod(str, Enum):
    PEARSON = "pearson"
    SPEARMAN = "spearman"
    KENDALL = "kendall"


@dataclass
class CorrelationResult:
    """Result of correlation analysis."""

    method: CorrelationMethod
    matrix: dict[str, dict[str, float]]  # column -> column -> correlation
    p_values: dict[str, dict[str, float]] | None = None
    interpretation: str = ""
    strong_pairs: list[tuple[str, str, float]] = field(default_factory=list)
    moderate_pairs: list[tuple[str, str, float]] = field(default_factory=list)
    weak_pairs: list[tuple[str, str, float]] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Regression Types
# --------------------------------------------------------------------------- #


class RegressionType(str, Enum):
    LINEAR = "linear"
    MULTIPLE = "multiple"
    POLYNOMIAL = "polynomial"
    RIDGE = "ridge"
    LASSO = "lasso"
    ELASTIC_NET = "elastic_net"


@dataclass
class RegressionResult:
    """Result of regression analysis."""

    regression_type: RegressionType
    target: str
    features: list[str]
    coefficients: dict[str, float]
    intercept: float
    r_squared: float
    adjusted_r_squared: float
    mse: float
    rmse: float
    mae: float
    p_values: dict[str, float]
    confidence_intervals: dict[str, tuple[float, float]]
    feature_importance: dict[str, float]
    residuals: list[float] | None = None
    business_interpretation: str = ""
    equation: str = ""


# --------------------------------------------------------------------------- #
# Forecasting Types
# --------------------------------------------------------------------------- #


class ForecastMethod(str, Enum):
    MOVING_AVERAGE = "moving_average"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    ARIMA = "arima"
    PROPHET = "prophet"
    HOLT_WINTERS = "holt_winters"


@dataclass
class ForecastPoint:
    """A single forecast point."""

    timestamp: datetime
    value: float
    lower_bound: float | None = None
    upper_bound: float | None = None


@dataclass
class ForecastResult:
    """Result of forecasting analysis."""

    method: ForecastMethod
    target_column: str
    train_size: int
    test_size: int | None
    forecast: list[ForecastPoint]
    metrics: dict[str, float]  # MAE, RMSE, MAPE, etc.
    trend: str  # "increasing", "decreasing", "stable"
    seasonality: dict[str, Any] | None = None
    business_interpretation: str = ""


# --------------------------------------------------------------------------- #
# Clustering Types
# --------------------------------------------------------------------------- #


class ClusteringMethod(str, Enum):
    KMEANS = "kmeans"
    DBSCAN = "dbscan"
    HIERARCHICAL = "hierarchical"
    GAUSSIAN_MIXTURE = "gaussian_mixture"


@dataclass
class ClusterProfile:
    """Profile of a single cluster."""

    cluster_id: int
    size: int
    size_pct: float
    centroid: dict[str, float]
    characteristics: dict[str, Any]  # key stats for this cluster
    business_label: str | None = None


@dataclass
class ClusteringResult:
    """Result of clustering analysis."""

    method: ClusteringMethod
    n_clusters: int
    cluster_labels: list[int]
    profiles: list[ClusterProfile]
    silhouette_score: float | None = None
    davies_bouldin_score: float | None = None
    calinski_harabasz_score: float | None = None
    business_segments: list[dict[str, Any]] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Anomaly Detection Types
# --------------------------------------------------------------------------- #


class AnomalyMethod(str, Enum):
    ISOLATION_FOREST = "isolation_forest"
    Z_SCORE = "z_score"
    MODIFIED_Z_SCORE = "modified_z_score"
    IQR = "iqr"
    LOCAL_OUTLIER_FACTOR = "local_outlier_factor"
    ELLIPTIC_ENVELOPE = "elliptic_envelope"


@dataclass
class AnomalyResult:
    """Result of anomaly detection."""

    method: AnomalyMethod
    anomaly_indices: list[int]
    anomaly_scores: list[float]
    n_anomalies: int
    anomaly_pct: float
    threshold: float
    explanation: str = ""
    affected_columns: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Time Series Types
# --------------------------------------------------------------------------- #


@dataclass
class PeriodComparison:
    """Comparison between two periods."""

    period_a_name: str
    period_b_name: str
    metric: str
    value_a: float
    value_b: float
    absolute_change: float
    pct_change: float
    direction: str  # "increase", "decrease", "stable"


@dataclass
class TimeSeriesResult:
    """Result of time series analysis."""

    rolling_averages: dict[int, list[float]]  # window -> values
    growth_rates: list[float]
    period_comparisons: list[PeriodComparison]
    trend: str  # "increasing", "decreasing", "stable"
    seasonality_strength: float | None = None
    business_interpretation: str = ""


# --------------------------------------------------------------------------- #
# Recommendation Types
# --------------------------------------------------------------------------- #


class RecommendationPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationCategory(str, Enum):
    OPPORTUNITY = "opportunity"
    RISK = "risk"
    OPTIMIZATION = "optimization"
    INVESTIGATION = "investigation"


@dataclass
class Recommendation:
    """A single business recommendation."""

    title: str
    description: str
    category: RecommendationCategory
    priority: RecommendationPriority
    confidence: float  # 0-1
    supporting_data: dict[str, Any]
    suggested_actions: list[str]
    estimated_impact: str | None = None
    effort_estimate: str | None = None  # "low", "medium", "high"


@dataclass
class RecommendationSet:
    """Collection of business recommendations."""

    recommendations: list[Recommendation]
    executive_summary: str
    total_opportunities: int
    total_risks: int
    quick_wins: list[Recommendation]
    strategic_initiatives: list[Recommendation]


# --------------------------------------------------------------------------- #
# Main Request/Response Types
# --------------------------------------------------------------------------- #


class AnalysisRequest(BaseModel):
    """Request to run an analysis."""

    model_config = ConfigDict(use_enum_values=True)

    analysis_type: AnalysisType
    data_source: str  # reference to data (SQL result, file, etc.)
    organization_id: UUID
    target_columns: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    output_format: str = "json"  # json, dataframe, parquet
    cache_ttl_seconds: int | None = 3600


class AnalysisResult(BaseModel):
    """Structured result of an analysis."""

    model_config = ConfigDict(use_enum_values=True)

    analysis_type: AnalysisType
    status: AnalysisStatus
    execution_ms: float
    query_id: str
    data: dict[str, Any] = Field(default_factory=dict)
    charts_data: list[dict[str, Any]] = Field(default_factory=list)
    executive_summary: str = ""
    technical_summary: str = ""
    warnings: list[str] = Field(default_factory=list)
    next_suggested_analyses: list[AnalysisType] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# --------------------------------------------------------------------------- #
# Visualization Data Types
# --------------------------------------------------------------------------- #


class ChartType(str, Enum):
    LINE = "line"
    BAR = "bar"
    SCATTER = "scatter"
    HEATMAP = "heatmap"
    HISTOGRAM = "histogram"
    BOX = "box"
    VIOLIN = "violin"
    PIE = "pie"
    AREA = "area"
    WATERFALL = "waterfall"
    SANKEY = "sankey"
    GEO = "geo"


@dataclass
class ChartData:
    """Data prepared for a specific chart type."""

    chart_type: ChartType
    title: str
    x_column: str | None = None
    y_columns: list[str] = field(default_factory=list)
    data: list[dict[str, Any]] = field(default_factory=list)
    layout: dict[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Hypothesis Testing Types
# --------------------------------------------------------------------------- #


class TestType(str, Enum):
    T_TEST_ONE_SAMPLE = "t_test_one_sample"
    T_TEST_TWO_SAMPLE = "t_test_two_sample"
    T_TEST_PAIRED = "t_test_paired"
    CHI_SQUARE = "chi_square"
    ANOVA_ONE_WAY = "anova_one_way"
    ANOVA_TWO_WAY = "anova_two_way"
    MANN_WHITNEY = "mann_whitney"
    WILCOXON = "wilcoxon"
    KRUSKAL_WALLIS = "kruskal_wallis"
    LEVENE = "levene"
    SHAPIRO_WILK = "shapiro_wilk"


@dataclass
class HypothesisTestResult:
    """Result of a statistical hypothesis test."""

    test_type: TestType
    statistic: float
    p_value: float
    degrees_of_freedom: int | None = None
    effect_size: float | None = None
    confidence_interval: tuple[float, float] | None = None
    reject_null: bool = False
    interpretation: str = ""
    assumptions_met: bool = True
    assumptions_notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# ORM-friendly base
# --------------------------------------------------------------------------- #


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)