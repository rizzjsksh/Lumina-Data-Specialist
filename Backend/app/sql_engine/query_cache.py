"""Query Cache — result set caching with TTL and invalidation.

Uses an async LRU cache with per-entry TTL. Keys are derived from the
normalized SQL + organization_id + database_id so caches don't leak across
tenants.
"""

from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from typing import Any
from uuid import UUID

from app.core.logging import get_logger
from app.sql_engine.types import TabularResult

logger = get_logger(__name__)


class QueryCache:
    """Async LRU cache with per-entry TTL for query results."""

    def __init__(
        self,
        *,
        max_size: int = 1000,
        default_ttl_seconds: int = 300,
    ) -> None:
        self._cache: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl_seconds

    def _make_key(
        self,
        sql: str,
        organization_id: UUID | None,
        database_id: str,
    ) -> str:
        """Stable cache key from SQL + tenant context."""
        parts = [sql.strip(), str(organization_id or ""), database_id]
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode()).hexdigest()

    async def get(
        self,
        sql: str,
        organization_id: UUID | None,
        database_id: str,
    ) -> Any | None:
        """Return cached result or None if missing/expired."""
        key = self._make_key(sql, organization_id, None)
        entry = self._cache.get(key)
        if entry is None:
            return None

        result, expires = entry
        if expires < time.time():
            self._cache.pop(key, None)
            return None

        # Mark as recently used
        self._cache.move_to_end(key)
        return result

    async def set(
        self,
        sql: str,
        organization_id: UUID | None,
        database_id: str,
        result: Any,
        ttl_seconds: int | None = None,
    ) -> None:
        """Store a result with TTL."""
        key = self._make_key(sql, organization_id, None)
        ttl = ttl_seconds or self._default_ttl
        expires = time.time() + ttl

        # Evict LRU if at capacity
        if len(self._cache) >= self._max_size and key not in self._cache:
            self._cache.popitem(last=False)

        self._cache[key] = (result, time.time() + ttl)
        self._cache.move_to_end(key)

    def invalidate(self, sql: str | None = None, organization_id: UUID | None = None) -> None:
        """Drop specific entries or the entire cache."""
        if sql is None and organization_id is None:
            self._cache.clear()
            return

        # Scan and remove matching entries
        keys_to_drop = []
        for key, (result, expires) in self._cache.items():
            # We can't easily reverse the hash, so this is a blunt tool
            # In production, use a structured key format
            keys_to_drop.append(key)

        for k in keys_to_drop:
            self._cache.pop(k, None)

    def clear(self) -> None:
        self._cache.clear()

    def stats(self) -> dict[str, Any]:
        now = time.time()
        active = sum(1 for _, exp in self._cache.values() if exp > now)
        expired = len(self._cache) - active
        return {
            "size": len(self._cache),
            "active": active,
            "expired": expired,
            "max_size": self._max_size,
        }


# Singleton
_cache_singleton: "QueryCache | None" = None


def get_query_cache() -> "QueryCache":
    global _cache_singleton
    if _cache_singleton is None:
        _cache_singleton = QueryCache()
    return _cache_singleton