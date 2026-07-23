"""SQLEngine — the single public façade for the SQL Intelligence pipeline.

Orchestrates the full pipeline:

    SQLRequest
        |
        v
    SchemaDiscovery   (cached schema lookup)
        |
        v
    Semantic Catalog  (business term resolution)
        |
        v
    SQL Planner       (NL + schema + catalog -> QueryPlan)
        |
        v
    SQL Generator     (QueryPlan -> raw SQL)
        |
        v
    SQL Validator     (safety + read-only + complexity)
        |  (rejected) -> ValidationError
        v
    SQL Optimizer     (complexity estimate + optional rewrite)
        |
        v
    Query Cache       (check/set cached results)
        |
        v
    SQL Executor      (run SQL via connector -> TabularResult)
        |
        v
    Business Interpreter (executive explanation)
        |
        v
    SQLResponse
"""

from __future__ import annotations

import time
import uuid
from typing import Any
from uuid import UUID

from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.connectors.postgres import PostgresConnector
from app.sql_engine.connectors.mysql import MySQLConnector
from app.sql_engine.connectors.sqlserver import SQLServerConnector
from app.sql_engine.connectors.oracle import OracleConnector
from app.sql_engine.connectors.snowflake import SnowflakeConnector
from app.sql_engine.connectors.bigquery import BigQueryConnector
from app.sql_engine.connectors.redshift import RedshiftConnector
from app.sql_engine.connectors.supabase import SupabaseConnector
from app.sql_engine.schema_discovery import SchemaDiscovery
from app.sql_engine.semantic_catalog import get_semantic_catalog
from app.sql_engine.planner import SQLPlanner
from app.sql_engine.sql_generator import SQLGenerator
from app.sql_engine.sql_validator import SQLValidator
from app.sql_engine.sql_optimizer import SQLOptimizer
from app.sql_engine.sql_executor import SQLExecutor
from app.sql_engine.query_cache import get_query_cache
from app.sql_engine.business_interpreter import ResultInterpreter
from app.sql_engine.types import (
    SQLRequest,
    SQLResponse,
    QueryPlan,
    SchemaInfo,
    ValidationResult,
    OptimizationResult,
    TabularResult,
    DatabaseProvider,
)

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Connector factory
# --------------------------------------------------------------------------- #


def _build_connector(provider: DatabaseProvider, config: dict[str, Any]) -> BaseConnector:
    """Instantiate the appropriate connector for ``provider``."""
    if provider == DatabaseProvider.POSTGRES:
        return PostgresConnector(config)
    if provider == DatabaseProvider.SUPABASE:
        from app.sql_engine.connectors.supabase import SupabaseConnector
        return SupabaseConnector(config)
    if provider == DatabaseProvider.REDSHIFT:
        from app.sql_engine.connectors.redshift import RedshiftConnector
        return RedshiftConnector(config)
    if provider == DatabaseProvider.MYSQL:
        from app.sql_engine.connectors.mysql import MySQLConnector
        return MySQLConnector(config)
    if provider == DatabaseProvider.SQLSERVER:
        from app.sql_engine.connectors.sqlserver import SQLServerConnector
        return SQLServerConnector(config)
    if provider == DatabaseProvider.ORACLE:
        from app.sql_engine.connectors.oracle import OracleConnector
        return OracleConnector(config)
    if provider == DatabaseProvider.SNOWFLAKE:
        from app.sql_engine.connectors.snowflake import SnowflakeConnector
        return SnowflakeConnector(config)
    if provider == DatabaseProvider.BIGQUERY:
        from app.sql_engine.connectors.bigquery import BigQueryConnector
        return BigQueryConnector(config)
    # Default fallback
    logger.warning("sql.unknown_provider", provider=provider)
    return PostgresConnector(config)


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #


class SQLEngine:
    """End-to-end SQL intelligence pipeline.

    All components are injectable so tests can substitute fakes.
    """

    def __init__(
        self,
        *,
        schema_discovery: SchemaDiscovery | None = None,
        planner: Any = None,  # SQLPlanner
        generator: Any = None,  # SQLGenerator
        validator: Any = None,  # SQLValidator
        optimizer: Any = None,  # SQLOptimizer
        executor: Any = None,  # SQLExecutor
        interpreter: Any = None,  # ResultInterpreter
    ) -> None:
        self._discovery = schema_discovery
        self._planner = planner
        self._generator = generator
        self._validator = validator
        self._optimizer = optimizer
        self._executor = executor
        self._interpreter = interpreter

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def execute(self, request: SQLRequest) -> SQLResponse:
        """Run the full pipeline and return a structured response."""
        started = time.perf_counter()
        query_id = str(uuid.uuid4())[:8]

        # ---- 0. Build / reuse the connector for this request ----
        connector = _build_connector(request.provider, request.connection_config)

        # ---- 1. Schema discovery (cached) ----
        if self._discovery is None:
            self._discovery = SchemaDiscovery(connector)
        schema = await self._discovery.get_schema(request.database_id)

        # ---- 2. Semantic catalog ----
        catalog = get_semantic_catalog().get(request.organization_id or UUID(int=0))

        # ---- 3. Planner: NL + schema + catalog -> QueryPlan ----
        from app.sql_engine.planner import SQLPlanner
        if self._planner is None:
            self._planner = SQLPlanner(self._discovery)
        plan = await self._planner.plan(
            natural_language=request.question,
            database_id=request.database_id,
            organization_id=request.organization_id or UUID(int=0),
            semantic_context=request.semantic_context,
        )

        # ---- 4. Generator: QueryPlan -> raw SQL ----
        from app.sql_engine.sql_generator import SQLGenerator
        if self._generator is None:
            self._generator = SQLGenerator()
        raw_sql = self._generator.generate(plan)

        # ---- 5. Validator: safety gate ----
        from app.sql_engine.sql_validator import SQLValidator
        if self._validator is None:
            self._validator = SQLValidator()
        validation = self._validator.validate(raw_sql, schema)
        if not validation.is_valid:
            logger.warning(
                "sql.validation.failed", sql=raw_sql[:200], errors=validation.errors
            )
            return SQLResponse(
                success=False,
                sql=raw_sql,
                error="; ".join(i.message for i in validation.issues),
                warnings=[i.message for i in validation.issues if i.severity.value == "WARNING"],
                query_id=query_id,
            )

        # ---- 6. Optimizer: complexity + optional rewrite ----
        from app.sql_engine.sql_optimizer import SQLOptimizer
        if self._optimizer is None:
            self._optimizer = SQLOptimizer()
        optimization: OptimizationResult = self._optimizer.optimize(
            plan=None, sql=raw_sql, schema=plan
        )
        final_sql = optimization.optimized_sql

        # ---- 7. Query Cache ----
        cache = get_query_cache()
        if request.use_cache:
            cached = await cache.get(final_sql, request.organization_id, request.database_id)
            if cached is not None:
                logger.info("sql.cache.hit", query_id=query_id)
                return SQLResponse(
                    success=True,
                    sql=final_sql,
                    results=cached.get("results", []),
                    columns=cached.get("columns", []),
                    row_count=cached.get("row_count", 0),
                    execution_ms=0.0,
                    complexity_score=optimization.complexity_score,
                    explanation=cached.get("explanation"),
                    cached=True,
                    query_id=query_id,
                )

        # ---- 8. Executor: run the SQL ----
        from app.sql_engine.sql_executor import SQLExecutor
        if self._executor is None:
            self._executor = SQLExecutor(connector)
        result = await self._executor.run(final_sql, max_rows=request.max_rows)

        # ---- 9. Cache the result ----
        if request.use_cache:
            await cache.set(
                final_sql,
                request.organization_id,
                request.database_id,
                {
                    "results": [dict(zip(result.columns, row)) for row in result.rows],
                    "columns": result.columns,
                    "row_count": result.row_count,
                    "explanation": None,  # filled after interpretation
                },
                ttl_seconds=request.cache_ttl_seconds,
            )

        # ---- 10. Business Interpreter ----
        from app.sql_engine.business_interpreter import ResultInterpreter
        if self._interpreter is None:
            self._interpreter = ResultInterpreter()
        interpretation = await self._interpreter.interpret(
            result=result,
            intent=plan.intent,
            sql=final_sql,
            organization_id=request.organization_id or UUID(int=0),
        )

        # Update cache with explanation
        if request.use_cache:
            await cache.set(
                final_sql,
                request.organization_id,
                request.database_id,
                {
                    "results": [dict(zip(result.columns, row)) for row in result.rows],
                    "columns": result.columns,
                    "row_count": result.row_count,
                    "explanation": interpretation.summary,
                },
                ttl_seconds=request.cache_ttl_seconds,
            )

        total_ms = round((time.perf_counter() - started) * 1000, 2)

        return SQLResponse(
            success=True,
            sql=final_sql,
            results=[dict(zip(result.columns, row)) for row in result.rows],
            columns=result.columns,
            row_count=result.row_count,
            execution_ms=total_ms,
            complexity_score=optimization.complexity_score,
            explanation=interpretation.summary,
            interpretation=interpretation,
            query_id=query_id,
            cached=False,
        )

    # ------------------------------------------------------------------ #
    # Convenience wrappers for testing / direct calls
    # ------------------------------------------------------------------ #

    async def plan_only(
        self,
        *,
        question: str,
        database_id: str,
        organization_id: UUID,
        semantic_context: dict[str, Any] | None = None,
    ):
        """Run only the planner step (used by the Supervisor's Task Router)."""
        if self._discovery is None:
            connector = _build_connector(DatabaseProvider.POSTGRES, {})
            self._discovery = SchemaDiscovery(connector)
        from app.sql_engine.planner import SQLPlanner
        if self._planner is None:
            self._planner = SQLPlanner(self._discovery)
        return await self._planner.plan(
            natural_language=question,
            database_id=database_id,
            organization_id=organization_id,
            semantic_context=semantic_context,
        )

    async def validate_sql(self, sql: str, schema: SchemaInfo | None = None) -> ValidationResult:
        """Run only the validator."""
        from app.sql_engine.sql_validator import SQLValidator
        if self._validator is None:
            self._validator = SQLValidator()
        return self._validator.validate(sql, schema)

    async def explain(self, request: "ExplainRequest") -> "ExplainResponse":
        """Explain a query without executing."""
        from app.sql_engine.types import ExplainRequest, ExplainResponse
        connector = _build_connector(request.provider, {})
        discovery = SchemaDiscovery(connector)
        schema = await discovery.get_schema(request.database_id)
        from app.sql_engine.planner import SQLPlanner
        planner = SQLPlanner(discovery)
        plan = await planner.plan(
            natural_language=request.question,
            database_id=request.database_id,
            organization_id=request.organization_id or UUID(int=0),
        )
        from app.sql_engine.sql_generator import SQLGenerator
        generator = SQLGenerator()
        raw_sql = generator.generate(plan)
        validation = self.validate_sql(raw_sql, schema) if self._validator else ValidationResult(is_valid=True, is_safe=True, issues=[])
        return ExplainResponse(
            query_plan=plan.__dict__,
            estimated_cost=None,
            estimated_rows=None,
            validation=validation,
        )


# --------------------------------------------------------------------------- #
# Singleton
# --------------------------------------------------------------------------- #


_engine_singleton: "SQLEngine | None" = None


def get_sql_engine() -> "SQLEngine":
    """Return the process-wide :class:`SQLEngine`."""
    global _engine_singleton  # noqa: PLW0603
    if _engine_singleton is None:
        _engine_singleton = SQLEngine()
    return _engine_singleton