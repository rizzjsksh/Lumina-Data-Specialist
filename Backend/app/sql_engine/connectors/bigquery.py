"""BigQuery connector — async via google-cloud-bigquery."""

from __future__ import annotations

import time
from typing import Any

from app.sql_engine.connectors.base import BaseConnector
from app.sql_engine.types import (
    ColumnInfo,
    DatabaseProvider,
    SchemaInfo,
    TabularResult,
)

# BigQuery doesn't use SQLAlchemy; uses native client
class BigQueryConnector(BaseConnector):
    provider = DatabaseProvider.BIGQUERY

    async def discover_schema(self, database_id: str) -> SchemaInfo:
        from google.cloud import bigquery  # noqa: PLC0415

        client_kwargs = self.connection_config.get("client_kwargs", {})
        client = bigquery.Client(**client_kwargs)
        dataset_id = self.connection_config.get("dataset_id", "")

        tables = []
        for table_ref in client.list_tables(dataset_id):
            table = client.get_table(table_ref)
            cols = [
                ColumnInfo(
                    name=field.name,
                    data_type=field.field_type,
                    nullable=field.mode in ("NULLABLE", "REPEATED"),
                    description=field.description,
                )
                for field in table.schema
            ]
            tables.append(TableInfo(
                schema=table_ref.dataset_id,
                name=table_ref.table_id,
                columns=cols,
                row_count=table.num_rows,
                is_view=table.table_type == "VIEW",
            ))

        return SchemaInfo(
            database_id=database_id,
            provider=self.provider,
            tables=tables,
            discovered_at=time.time(),
        )

    async def execute_query(self, sql: str, *, max_rows: int = 1000) -> TabularResult:
        from google.cloud import bigquery  # noqa: PLC0415

        client_kwargs = self.connection_config.get("client_kwargs", {})
        client = bigquery.Client(**client_kwargs)
        started = time.perf_counter()
        job = client.query(sql)
        result = job.result(max_results=max_rows)
        columns = [field.name for field in result.schema]
        rows = [list(r.values()) for r in result]
        return TabularResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            execution_ms=round((time.perf_counter() - started) * 1000, 2),
        )