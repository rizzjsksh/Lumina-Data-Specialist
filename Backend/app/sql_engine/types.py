"""Core types for the SQL Intelligence Engine.

These dataclasses and Pydantic models form the contract between all
pipeline stages. They are designed to be serializable, versionable,
and extensible.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# --------------------------------------------------------------------------- #
# Provider identification
# --------------------------------------------------------------------------- #


class DatabaseProvider(str, Enum):
    """Supported database backends."""

    POSTGRES = "postgres"
    MYSQL = "mysql"
    SQLSERVER = "sqlserver"
    ORACLE = "oracle"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    REDSHIFT = "redshift"
    SUPABASE = "supabase"


# --------------------------------------------------------------------------- #
# Schema metadata
# --------------------------------------------------------------------------- #


class ConstraintType(str, Enum):
    PRIMARY_KEY = "PRIMARY KEY"
    FOREIGN_KEY = "FOREIGN KEY"
    UNIQUE = "UNIQUE"
    CHECK = "CHECK"
    NOT_NULL = "NOT NULL"
    EXCLUDE = "EXCLUDE"


@dataclass
class ColumnInfo:
    """A single column in a discovered table."""

    name: str
    data_type: str
    nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_key_ref: str | None = None  # "other_table.other_column"
    default: str | None = None
    description: str | None = None
    # Stats
    distinct_count: int | None = None
    null_count: int | None = None
    min_value: Any = None
    max_value: Any = None
    most_common_values: list[Any] = field(default_factory=list)


@dataclass
class IndexInfo:
    """An index on a table."""

    name: str
    columns: list[str]
    is_unique: bool = False
    index_type: str = "BTREE"
    is_partial: bool = False
    definition: str | None = None


@dataclass
class ConstraintInfo:
    """A table constraint."""

    name: str
    constraint_type: ConstraintType
    columns: list[str]
    referenced_table: str | None = None
    referenced_columns: list[str] | None = None
    definition: str | None = None


@dataclass
class TableInfo:
    """A discovered table or view."""

    schema: str
    name: str
    columns: list[ColumnInfo] = field(default_factory=list)
    indexes: list[IndexInfo] = field(default_factory=list)
    constraints: list[ConstraintInfo] = field(default_factory=list)
    row_count: int | None = None
    size_bytes: int | None = None
    is_view: bool = False
    is_materialized: bool = False
    description: str | None = None

    @property
    def qualified_name(self) -> str:
        return f"{self.schema}.{self.name}"


@dataclass
class RelationshipInfo:
    """A foreign-key relationship between two tables."""

    from_table: str
    from_column: str
    to_table: str
    to_column: str
    constraint_name: str | None = None


@dataclass
class SchemaInfo:
    """Cached metadata for an entire database schema."""

    database_id: str
    provider: DatabaseProvider
    tables: list[TableInfo] = field(default_factory=list)
    relationships: list[RelationshipInfo] = field(default_factory=list)
    discovered_at: float = 0.0

    def find_table(self, name: str) -> TableInfo | None:
        """Case-insensitive lookup by table name (with or without schema)."""
        name_lower = name.lower()
        for t in self.tables:
            if t.name.lower() == name_lower or t.qualified_name.lower() == name_lower:
                return t
        return None


# --------------------------------------------------------------------------- #
# Semantic Catalog
# --------------------------------------------------------------------------- #


@dataclass
class BusinessDefinition:
    """A business-friendly name + description for a technical asset."""

    technical_name: str
    business_name: str
    description: str
    synonyms: list[str] = field(default_factory=list)


@dataclass
class KPI:
    """A Key Performance Indicator definition."""

    name: str
    formula: str  # e.g., "SUM(revenue) / COUNT(DISTINCT customer_id)"
    description: str
    unit: str = ""
    dimensions: list[str] = field(default_factory=list)  # e.g., ["region", "product"]
    filters: dict[str, Any] = field(default_factory=dict)
    owner: str | None = None
    tags: list[str] = field(default_factory=list)


@dataclass
class Metric:
    """A reusable metric definition."""

    name: str
    expression: str  # SQL expression, e.g., "SUM(amount)"
    description: str
    data_type: str = "numeric"
    format: str | None = None  # e.g., "currency", "percentage"
    synonyms: list[str] = field(default_factory=list)


@dataclass
class Dimension:
    """A reusable dimension definition."""

    name: str
    column: str
    description: str
    hierarchy: list[str] = field(default_factory=list)  # e.g., ["year", "quarter", "month"]
    synonyms: list[str] = field(default_factory=list)


@dataclass
class CalculatedField:
    """A computed field derived from other columns."""

    name: str
    expression: str
    description: str
    data_type: str
    depends_on: list[str] = field(default_factory=list)


@dataclass
class SemanticCatalog:
    """Organization-wide semantic layer."""

    organization_id: UUID
    business_definitions: dict[str, BusinessDefinition] = field(default_factory=dict)
    kpis: dict[str, KPI] = field(default_factory=dict)
    metrics: dict[str, Metric] = field(default_factory=dict)
    dimensions: dict[str, Dimension] = field(default_factory=dict)
    calculated_fields: dict[str, CalculatedField] = field(default_factory=dict)
    synonyms: dict[str, list[str]] = field(default_factory=dict)  # technical -> [business terms]
    updated_at: datetime = field(default_factory=datetime.utcnow)
    version: int = 1


# --------------------------------------------------------------------------- #
# Query Plan (output of SQLPlanner, input to SQLGenerator)
# --------------------------------------------------------------------------- #


class JoinType(str, Enum):
    INNER = "INNER"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    FULL = "FULL"


@dataclass
class JoinSpec:
    """A single JOIN in the query plan."""

    table: str
    alias: str
    join_type: JoinType = JoinType.INNER
    on: str | None = None  # raw ON condition, e.g. "t1.id = t2.t1_id"


@dataclass
class FilterSpec:
    """A WHERE-clause fragment."""

    column: str  # "table.column" or just "column"
    operator: str  # =, >, <, >=, <=, !=, IN, LIKE, BETWEEN, IS NULL, etc.
    value: Any


@dataclass
class AggregationSpec:
    """One aggregation in the SELECT or HAVING clause."""

    function: str  # SUM, COUNT, AVG, MIN, MAX
    column: str
    alias: str | None = None


@dataclass
class WindowSpec:
    """A window-function specification."""

    function: str  # ROW_NUMBER, RANK, SUM, AVG, etc.
    column: str
    partition_by: list[str] = field(default_factory=list)
    order_by: list[str] = field(default_factory=list)
    alias: str | None = None


@dataclass
class QueryPlan:
    """Structured input to the SQL generator."""

    intent: str  # human-readable label
    base_table: str
    base_alias: str = "t"
    selects: list[str] = field(default_factory=list)  # "t.col", "t.col AS x"
    joins: list[JoinSpec] = field(default_factory=list)
    filters: list[FilterSpec] = field(default_factory=list)
    aggregations: list[AggregationSpec] = field(default_factory=list)
    windows: list[WindowSpec] = field(default_factory=list)
    group_by: list[str] = field(default_factory=list)
    having: list[FilterSpec] = field(default_factory=list)
    order_by: list[tuple[str, str]] = field(default_factory=list)  # (column, ASC|DESC)
    limit: int | None = None
    offset: int | None = None
    ctes: list[dict[str, Any]] = field(default_factory=list)  # [{name, plan, columns}]
    distinct: bool = False


# --------------------------------------------------------------------------- #
# Validation + optimization
# --------------------------------------------------------------------------- #


@dataclass
class ValidationResult:
    """Output of the SQL validator."""

    is_valid: bool
    is_safe: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    forbidden_keywords: list[str] = field(default_factory=list)
    estimated_cost: float | None = None


@dataclass
class ComplexityEstimate:
    """Rough complexity classification."""

    score: int  # 1 (trivial) .. 10 (very heavy)
    estimated_rows: int | None = None
    full_scan_likely: bool = False
    suggested_indexes: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class OptimizationResult:
    """Output of the optimizer."""

    optimized_sql: str
    complexity: ComplexityEstimate
    rewritten: bool = False
    changes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Execution result
# --------------------------------------------------------------------------- #


@dataclass
class TabularResult:
    """Structured result set returned by the executor."""

    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool = False
    execution_ms: float = 0.0
    query_id: str | None = None


# --------------------------------------------------------------------------- #
# Public request / response payloads
# --------------------------------------------------------------------------- #


class SQLRequest(BaseModel):
    """Inbound structured request accepted by SQLEngine.execute."""

    model_config = ConfigDict(use_enum_values=True)

    natural_language: str = Field(
        ..., description="What the user wants to know, in plain English."
    )
    database_id: str = Field(
        ..., description="Identifier of the target database/tenant connection."
    )
    provider: DatabaseProvider = DatabaseProvider.POSTGRES
    connection_config: dict[str, Any] = Field(
        default_factory=dict,
        description="Override credentials/params for this request.",
    )
    max_rows: int = Field(default=1000, ge=1, le=100_000)
    organization_id: UUID | None = None
    semantic_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional: business terms, date ranges, etc.",
    )
    stream: bool = False
    cache_ttl_seconds: int | None = None


class SQLExecutionResponse(BaseModel):
    """Response from SQLEngine.execute."""

    success: bool = True
    sql: str = ""
    results: list[dict[str, Any]] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)
    row_count: int = 0
    execution_ms: float = 0.0
    complexity_score: int = 0
    explanation: str | None = None
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None
    query_id: str | None = None
    cached: bool = False


# Alias for backward compatibility
SQLResponse = SQLExecutionResponse


class InsightType(str, Enum):
    """Types of business insights."""

    TREND = "trend"
    ANOMALY = "anomaly"
    COMPARISON = "comparison"
    CORRELATION = "correlation"
    OUTLIER = "outlier"
    SEASONALITY = "seasonality"
    FORECAST = "forecast"
    RECOMMENDATION = "recommendation"


class BusinessInsight(BaseModel):
    """A single business insight derived from data."""

    type: InsightType
    title: str
    description: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_data: dict[str, Any] = Field(default_factory=dict)
    suggested_followup: list[str] = Field(default_factory=list)


class BusinessInterpretation(BaseModel):
    """Complete business interpretation of a query result."""

    summary: str
    insights: list[BusinessInsight] = Field(default_factory=list)
    key_metrics: dict[str, Any] = Field(default_factory=dict)
    narrative: str = ""
    suggested_questions: list[str] = Field(default_factory=list)