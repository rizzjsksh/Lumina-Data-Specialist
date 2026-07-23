"""Supabase connector — delegates to the Postgres adapter.

Supabase exposes a standard Postgres connection, so the implementation is a
thin specialisation of :class:`PostgresConnector`.
"""

from __future__ import annotations

from app.sql_engine.connectors.postgres import PostgresConnector
from app.sql_engine.types import DatabaseProvider, SchemaInfo, TabularResult


class SupabaseConnector(PostgresConnector):
    provider = DatabaseProvider.SUPABASE

    async def discover_schema(self, database_id: str) -> SchemaInfo:
        return await super().discover_schema(database_id)

    async def execute_query(self, sql: str, *, max_rows: int = 1000) -> TabularResult:
        return await super().execute_query(sql, max_rows=max_rows)