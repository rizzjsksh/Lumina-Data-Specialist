"""Oracle connector — async via SQLAlchemy + oracledb."""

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

logger = None  # lazy


class OracleConnector(BaseConnector):
    provider = DatabaseProvider.ORACLE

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
                        owner,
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

                    key = (owner, table_name)
                    if key not in tables_map:
                        tables_map[key] = TableInfo(
                            schema=owner,
                            name=table_name,
                            is_view=bool(is_view),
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
            c.OWNER,
            c.TABLE_NAME,
            CASE WHEN v.VIEW_NAME IS NOT NULL THEN 1 ELSE 0 END AS is_view,
            c.COLUMN_NAME,
            c.DATA_TYPE,
            c.NULLABLE = 'Y' AS nullable,
            CASE WHEN pk.COLUMN_NAME IS NOT NULL THEN 1 ELSE 0 END AS is_pk,
            CASE WHEN fk.COLUMN_NAME IS NOT NULL THEN 1 ELSE 0 END AS is_fk,
            fk.R_TABLE_NAME,
            fk.R_COLUMN_NAME,
            c.DATA_DEFAULT,
            cc.COMMENTS AS column_description,
            t.NUM_ROWS AS row_count,
            t.BLOCKS * t.AVG_ROW_LEN AS table_size,
            tc.COMMENTS AS table_description,
            i.INDEX_NAME,
            i.COLUMN_NAME AS index_cols,
            i.UNIQUENESS = 'UNIQUE' AS index_unique,
            'BTREE' AS index_type,
            tc2.CONSTRAINT_NAME,
            tc2.CONSTRAINT_TYPE,
            LISTAGG(cc.COLUMN_NAME, ',') WITHIN GROUP (ORDER BY cc.POSITION) AS constraint_cols,
            rc.TABLE_NAME AS ref_table,
            LISTAGG(rcc.COLUMN_NAME, ',') WITHIN GROUP (ORDER BY rcc.POSITION) AS ref_cols
        FROM ALL_TAB_COLUMNS c
        JOIN ALL_TABLES t
          ON t.OWNER = c.OWNER
         AND t.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN ALL_VIEWS v
          ON v.OWNER = c.OWNER
         AND v.VIEW_NAME = c.TABLE_NAME
        LEFT JOIN (
            SELECT cc.OWNER, cc.TABLE_NAME, cc.COLUMN_NAME
            FROM ALL_CONS_COLUMNS cc
            JOIN ALL_CONSTRAINTS ac
              ON ac.OWNER = cc.OWNER
             AND ac.CONSTRAINT_NAME = cc.CONSTRAINT_NAME
            WHERE ac.CONSTRAINT_TYPE = 'P'
        ) pk ON pk.OWNER = c.OWNER
           AND pk.TABLE_NAME = c.TABLE_NAME
           AND pk.COLUMN_NAME = c.COLUMN_NAME
        LEFT JOIN (
            SELECT cc.OWNER, cc.TABLE_NAME, cc.COLUMN_NAME,
                   c_r.OWNER AS R_OWNER, c_r.TABLE_NAME AS R_TABLE_NAME, c_r.COLUMN_NAME AS R_COLUMN_NAME
            FROM ALL_CONS_COLUMNS cc
            JOIN ALL_CONSTRAINTS ac
              ON ac.OWNER = cc.OWNER
             AND ac.CONSTRAINT_NAME = cc.CONSTRAINT_NAME
            JOIN ALL_CONS_COLUMNS c_r
              ON c_r.OWNER = ac.R_OWNER
             AND c_r.CONSTRAINT_NAME = ac.R_CONSTRAINT_NAME
            WHERE ac.CONSTRAINT_TYPE = 'R'
        ) fk ON fk.OWNER = c.OWNER
           AND fk.TABLE_NAME = c.TABLE_NAME
           AND fk.COLUMN_NAME = c.COLUMN_NAME
        LEFT JOIN ALL_COL_COMMENTS cc
          ON cc.OWNER = c.OWNER
         AND cc.TABLE_NAME = c.TABLE_NAME
         AND cc.COLUMN_NAME = c.COLUMN_NAME
        LEFT JOIN ALL_INDEXES i
          ON i.OWNER = c.OWNER
         AND i.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN ALL_TAB_COMMENTS tc
          ON tc.OWNER = c.OWNER
         AND tc.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN ALL_CONSTRAINTS tc2
          ON tc2.OWNER = c.OWNER
         AND tc2.TABLE_NAME = c.TABLE_NAME
        LEFT JOIN ALL_CONS_COLUMNS cc
          ON cc.OWNER = tc2.OWNER
         AND cc.CONSTRAINT_NAME = tc2.CONSTRAINT_NAME
        LEFT JOIN ALL_CONSTRAINTS rc
          ON rc.OWNER = tc2.R_OWNER
         AND rc.CONSTRAINT_NAME = tc2.R_CONSTRAINT_NAME
        LEFT JOIN ALL_CONS_COLUMNS rcc
          ON rcc.OWNER = rc.OWNER
         AND rcc.CONSTRAINT_NAME = rc.CONSTRAINT_NAME
        WHERE c.OWNER NOT IN ('SYS', 'SYSTEM', 'OUTLN', 'DBSNMP', 'XDB', 'WMSYS', 'CTXSYS')
        ORDER BY c.OWNER, c.TABLE_NAME, c.COLUMN_ID
    """