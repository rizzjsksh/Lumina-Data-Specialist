"""Redshift connector — shares Postgres wire protocol."""

from __future__ import annotations

from app.sql_engine.connectors.postgres import PostgresConnector
from app.sql_engine.types import DatabaseProvider, SchemaInfo, TabularResult


class RedshiftConnector(PostgresConnector):
    """Redshift uses Postgres wire protocol; reuse the Postgres adapter."""

    provider = DatabaseProvider.REDSHIFT

    async def discover_schema(self, database_id: str) -> SchemaInfo:
        return await super().discover_schema(database_id)

    async def execute_query(self, sql: str, *, max_rows: int = 1000) -> TabularResult:
        return await super().execute_query(sql, max_rows=max_rows)