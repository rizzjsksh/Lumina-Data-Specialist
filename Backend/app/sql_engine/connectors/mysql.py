"""MySQL connector — async via SQLAlchemy + asyncmy."""

from __future__ import annotations

import time
from typing import Any

from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.types import (
    ColumnInfo,
    ConstraintInfo,
    ConstraintType,
    DatabaseProvider,
    IndexInfo,
    RelationshipInfo,
    SchemaInfo,
    TableInfo,
    TabularResult,
)

logger = None  # lazy init


class MySQLConnector(BaseConnector):
    provider = DatabaseProvider.MYSQL

    async def discover_schema(self, database_id: str) -> SchemaInfo:
        from sqlalchemy import text  # noqa: PLC0415
        from sqlalchemy.ext.asyncio import create_async_engine  # noqa: PLC0415

        url = self.connection_config.get("url", "")
        if not url:
            return SchemaInfo(database_id=database_id, provider=self.provider)

        global logger
        if logger is None:
            from app.core.logging import get_logger
            logger = get_logger(__name__)

        engine = create_async_engine(url, pool_pre_ping=True)
        try:
            async with engine.connect() as session:
                result = await session.execute(text(self._DISCOVERY_SQL))
                tables_map: dict[tuple[str, str], TableInfo] = {}
                for row in result:
                    (
                        schema_name,
                        table_name,
                        is_view,
                        col_name,
                        data_type,
                        nullable,
                        is_pk,
                        is_fk,
                        fk_ref_table,
                        fk_ref_col,
                        col_default,
                        col_comment,
                        row_count,
                        table_size,
                        table_comment,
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
                            row_count=int(row_count) if row_count else None,
                            size_bytes=int(table_size) if table_size else None,
                            description=table_comment,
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
                            description=col_comment,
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

    _DISCOVERY_SQL = """
        SELECT
            c.TABLE_SCHEMA,
            c.TABLE_NAME,
            c.TABLE_TYPE = 'VIEW' AS is_view,
            c.COLUMN_NAME,
            c.DATA_TYPE,
            c.IS_NULLABLE = 'YES' AS nullable,
            CASE WHEN pk.COLUMN_NAME IS NOT NULL THEN TRUE ELSE FALSE END AS is_pk,
            CASE WHEN fk.COLUMN_NAME IS NOT NULL THEN TRUE ELSE FALSE END AS is_fk,
            fk.REFERENCED_TABLE_NAME,
            fk.REFERENCED_COLUMN_NAME,
            c.COLUMN_DEFAULT,
            c.COLUMN_COMMENT,
            t.TABLE_ROWS,
            (t.DATA_LENGTH + t.INDEX_LENGTH) AS table_size,
            t.TABLE_COMMENT,
            i.INDEX_NAME,
            GROUP_CONCAT(i.COLUMN_NAME ORDER BY i.SEQ_IN_INDEX) AS index_columns,
            i.NON_UNIQUE = 0 AS index_unique,
            'BTREE' AS index_type,
            tc.CONSTRAINT_NAME,
            tc.CONSTRAINT_TYPE,
            GROUP_CONCAT(kcu.COLUMN_NAME ORDER BY kcu.ORDINAL_POSITION) AS constraint_cols,
            kcu.REFERENCED_TABLE_NAME,
            GROUP_CONCAT(kcu.REFERENCED_COLUMN_NAME ORDER BY kcu.ORDINAL_POSITION) AS ref_cols
        FROM INFORMATION_SCHEMA.COLUMNS c
        JOIN INFORMATION_SCHEMA.TABLES t
          ON t.TABLE_SCHEMA = c.TABLE_SCHEMA
         AND t.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN (
            SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
            WHERE CONSTRAINT_NAME IN (
                SELECT CONSTRAINT_NAME FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
                WHERE CONSTRAINT_TYPE = 'PRIMARY KEY'
            )
        ) pk ON pk.TABLE_SCHEMA = c.TABLE_SCHEMA
           AND pk.TABLE_NAME = c.TABLE_NAME
           AND pk.COLUMN_NAME = c.COLUMN_NAME
        LEFT JOIN (
            SELECT kcu.TABLE_SCHEMA, kcu.TABLE_NAME, kcu.COLUMN_NAME,
                   kcu.REFERENCED_TABLE_NAME, kcu.REFERENCED_COLUMN_NAME
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
            JOIN INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS rc
              ON kcu.CONSTRAINT_NAME = rc.CONSTRAINT_NAME
             AND kcu.TABLE_SCHEMA = rc.CONSTRAINT_SCHEMA
        ) fk ON fk.TABLE_SCHEMA = c.TABLE_SCHEMA
           AND fk.TABLE_NAME = c.TABLE_NAME
           AND fk.COLUMN_NAME = c.COLUMN_NAME
        LEFT JOIN INFORMATION_SCHEMA.STATISTICS i
          ON i.TABLE_SCHEMA = c.TABLE_SCHEMA
         AND i.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
          ON tc.TABLE_SCHEMA = c.TABLE_SCHEMA
         AND tc.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
          ON tc.CONSTRAINT_NAME = kcu.CONSTRAINT_NAME
         AND tc.TABLE_SCHEMA = kcu.TABLE_SCHEMA
        WHERE c.TABLE_SCHEMA NOT IN ('information_schema', 'mysql', 'performance_schema', 'sys')
        ORDER BY c.TABLE_SCHEMA, c.TABLE_NAME, c.ORDINAL_POSITION
    """