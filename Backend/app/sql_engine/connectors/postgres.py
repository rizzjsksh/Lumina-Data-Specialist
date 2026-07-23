"""PostgreSQL connector — async via SQLAlchemy + asyncpg.

Uses the SQLAlchemy async engine pattern so connection pooling works across
every async caller.
"""

from __future__ import annotations

import time
from typing import Any

from app.core.logging import get_logger
from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.types import (
    ColumnInfo,
    ConstraintInfo,
    ConstraintType,
    DatabaseProvider,
    IndexInfo,
    SchemaInfo,
    TableInfo,
    TabularResult,
)

logger = get_logger(__name__)


class PostgresConnector(BaseConnector):
    provider = DatabaseProvider.POSTGRES

    async def discover_schema(self, database_id: str) -> SchemaInfo:
        """Discover schema using information_schema + pg_catalog."""
        from sqlalchemy import text  # noqa: PLC0415
        from sqlalchemy.ext.asyncio import create_async_engine  # noqa: PLC0415

        url = self.connection_config.get("url", "")
        if not url:
            return SchemaInfo(database_id=database_id, provider=self.provider)

        engine = create_async_engine(url, pool_pre_ping=True)

        started = time.perf_counter()
        try:
            async with engine.connect() as session:
                # Tables + columns + constraints
                result = await session.execute(text(self._DISCOVERY_SQL))
                tables_map: dict[tuple[str, str], TableInfo] = {}
                for row in result:
                    (
                        schema_name,
                        table_name,
                        is_view,
                        is_materialized,
                        col_name,
                        data_type,
                        nullable,
                        is_pk,
                        is_fk,
                        fk_ref_table,
                        fk_ref_col,
                        col_default,
                        col_description,
                        row_count,
                        table_size,
                        table_description,
                        index_name,
                        index_cols,
                        index_unique,
                        index_type,
                        constraint_name,
                        constraint_type,
                        constraint_cols,
                        ref_table,
                        ref_cols,
                    ) = row

                    key = (schema_name, table_name)
                    if key not in tables_map:
                        tables_map[key] = TableInfo(
                            schema=schema_name,
                            name=table_name,
                            is_view=bool(is_view),
                            is_materialized=bool(is_materialized),
                            row_count=int(row_count) if row_count else None,
                            size_bytes=int(table_size) if table_size else None,
                            description=table_description,
                        )

                    tbl = tables_map[key]
                    tbl.columns.append(
                        ColumnInfo(
                            name=col_name,
                            data_type=data_type,
                            nullable=bool(nullable),
                            is_primary_key=bool(is_pk),
                            is_foreign_key=bool(is_fk),
                            foreign_key_ref=f"{fk_ref_table}.{fk_ref_col}" if fk_ref_table else None,
                            default=col_default,
                            description=col_description,
                        )
                    )

                    if index_name:
                        existing = next(
                            (i for i in tbl.indexes if i.name == index_name), None
                        )
                        if existing:
                            existing.columns = index_cols
                        else:
                            tbl.indexes.append(
                                IndexInfo(
                                    name=index_name,
                                    columns=index_cols,
                                    is_unique=bool(index_unique),
                                    index_type=index_type,
                                )
                            )

                    if constraint_name:
                        existing_c = next(
                            (c for c in tbl.constraints if c.name == constraint_name), None
                        )
                        if not existing_c:
                            tbl.constraints.append(
                                ConstraintInfo(
                                    name=constraint_name,
                                    constraint_type=ConstraintType(constraint_type),
                                    columns=constraint_cols,
                                    referenced_table=ref_table,
                                    referenced_columns=ref_cols,
                                )
                            )

                tables = list(tables_map.values())

                # Relationships (FKs)
                from app.sql_engine.types import RelationshipInfo

                relationships = []
                for tbl in tables:
                    for col in tbl.columns:
                        if col.is_foreign_key and col.foreign_key_ref:
                            ref_tbl, ref_col = col.foreign_key_ref.split(".", 1)
                            relationships.append(
                                RelationshipInfo(
                                    from_table=tbl.qualified_name,
                                    from_column=col.name,
                                    to_table=ref_tbl,
                                    to_column=ref_col,
                                )
                            )

                elapsed = round((time.perf_counter() - started) * 1000, 2)
                logger.info(
                    "schema.discovered",
                    database_id=database_id,
                    tables=len(tables),
                    elapsed_ms=elapsed,
                )

                return SchemaInfo(
                    database_id=database_id,
                    provider=self.provider,
                    tables=tables,
                    relationships=relationships,
                    discovered_at=time.time(),
                )
        finally:
            await engine.dispose()

    async def execute_query(self, sql: str, *, max_rows: int = 1000) -> TabularResult:
        from sqlalchemy import text  # noqa: PLC0415
        from sqlalchemy.ext.asyncio import create_async_engine  # noqa: PLC0415

        url = self.connection_config.get("url", "")
        if not url:
            return TabularResult(columns=[], rows=[], row_count=0)

        engine = create_async_engine(url, pool_pre_ping=True)
        started = time.perf_counter()
        truncated = False

        try:
            async with engine.connect() as session:
                result = await session.execute(text(sql))
                columns = list(result.keys())
                rows_raw = result.fetchmany(max_rows + 1)
                if len(rows_raw) > max_rows:
                    truncated = True
                    rows_raw = rows_raw[:max_rows]
                rows = [list(r) for r in rows_raw]

            return TabularResult(
                columns=columns,
                rows=rows,
                row_count=len(rows),
                truncated=truncated,
                execution_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        finally:
            await engine.dispose()

    # ------------------------------------------------------------------ #
    # Discovery SQL
    # ------------------------------------------------------------------ #

    _DISCOVERY_SQL = """
        WITH cols AS (
            SELECT
                c.table_schema,
                c.table_name,
                c.column_name,
                c.data_type,
                c.is_nullable = 'YES' AS nullable,
                CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END AS is_pk,
                CASE WHEN fk.column_name IS NOT NULL THEN true ELSE false END AS is_fk,
                fk.foreign_table_name,
                fk.foreign_column_name,
                c.column_default,
                pgd.description AS column_description
            FROM information_schema.columns c
            LEFT JOIN (
                SELECT ku.table_schema, ku.table_name, ku.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage ku
                  ON tc.constraint_name = ku.constraint_name
                 AND tc.table_schema = ku.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
            ) pk ON pk.table_schema = c.table_schema
               AND pk.table_name = c.table_name
               AND pk.column_name = c.column_name
            LEFT JOIN (
                SELECT ku.table_schema, ku.table_name, ku.column_name,
                       ccu.table_name AS foreign_table_name,
                       ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage ku
                  ON tc.constraint_name = ku.constraint_name
                 AND tc.table_schema = ku.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON tc.constraint_name = ccu.constraint_name
                 AND tc.table_schema = ccu.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
            ) fk ON fk.table_schema = c.table_schema
               AND fk.table_name = c.table_name
               AND fk.column_name = c.column_name
            LEFT JOIN pg_catalog.pg_description pgd
              ON pgd.objoid = (c.table_schema||'.'||c.table_name)::regclass::oid
             AND pgd.objsubid = c.ordinal_position
            WHERE c.table_schema NOT IN ('pg_catalog', 'information_schema')
        ),
        tbl AS (
            SELECT
                c.table_schema,
                c.table_name,
                c.table_type = 'VIEW' AS is_view,
                false AS is_materialized,
                obj_description(c.table_schema||'.'||c.table_name, 'pg_class') AS table_description,
                pg_total_relation_size(c.table_schema||'.'||c.table_name) AS table_size,
                (SELECT reltuples::bigint FROM pg_class WHERE oid = (c.table_schema||'.'||c.table_name)::regclass) AS row_count
            FROM information_schema.tables c
            WHERE c.table_schema NOT IN ('pg_catalog', 'information_schema')
              AND c.table_type IN ('BASE TABLE', 'VIEW')
        ),
        idx AS (
            SELECT
                i.schemaname AS table_schema,
                i.tablename AS table_name,
                i.indexname AS index_name,
                array_agg(a.attname ORDER BY a.attnum) AS index_columns,
                i.indexdef LIKE '%UNIQUE%' AS is_unique,
                'BTREE' AS index_type
            FROM pg_indexes i
            JOIN pg_class c ON c.relname = i.tablename
            JOIN pg_namespace n ON n.nspname = i.schemaname
            JOIN pg_index pi ON pi.indexrelid = c.oid
            JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY(pi.indkey)
            GROUP BY i.schemaname, i.tablename, i.indexname, i.indexdef
        ),
        cons AS (
            SELECT
                tc.table_schema,
                tc.table_name,
                tc.constraint_name,
                tc.constraint_type,
                array_agg(kcu.column_name ORDER BY kcu.ordinal_position) AS constraint_cols,
                ccu.table_name AS ref_table,
                array_agg(ccu.column_name ORDER BY ccu.ordinal_position) AS ref_cols
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            LEFT JOIN information_schema.constraint_column_usage ccu
              ON tc.constraint_name = ccu.constraint_name
             AND tc.table_schema = ccu.table_schema
            WHERE tc.table_schema NOT IN ('pg_catalog', 'information_schema')
            GROUP BY tc.table_schema, tc.table_name, tc.constraint_name, tc.constraint_type, ccu.table_name
        )
        SELECT
            c.table_schema,
            c.table_name,
            t.is_view,
            t.is_materialized,
            c.column_name,
            c.data_type,
            c.nullable,
            c.is_pk,
            c.is_fk,
            c.foreign_table_name,
            c.foreign_column_name,
            c.column_default,
            c.column_description,
            t.row_count,
            t.table_size,
            t.table_description,
            i.index_name,
            i.index_columns,
            i.is_unique,
            i.index_type,
            cn.constraint_name,
            cn.constraint_type,
            cn.constraint_cols,
            cn.ref_table,
            cn.ref_cols
        FROM cols c
        JOIN tbl t ON t.table_schema = c.table_schema AND t.table_name = c.table_name
        LEFT JOIN idx i ON i.table_schema = c.table_schema AND i.table_name = c.table_name
        LEFT JOIN cons cn ON cn.table_schema = c.table_schema AND cn.table_name = c.table_name
        ORDER BY c.table_schema, c.table_name, c.column_name
    """