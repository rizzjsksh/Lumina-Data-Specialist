"""Provider-based memory abstraction for the multi-agent system.

This module preserves the :class:`MemoryManager` interface used by the
Supervisor and tool adapters. The concrete provider is selected via
configuration so the backend can run with the default in-memory implementation
or an optional Cognee plugin when installed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable
from uuid import UUID

from app.core.config import get_settings
from app.core.logging import get_logger
from app.memory.providers import (
    CogneeProvider,
    FutureGraphProvider,
    FutureNvidiaMemoryProvider,
    InMemoryProvider,
)

logger = get_logger(__name__)


@dataclass
class MemoryRecord:
    """Single unit of memory returned or stored by the manager."""

    id: UUID
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float | None = None


@runtime_checkable
class MemoryManager(Protocol):
    """Pluggable memory backend contract."""

    async def store_memory(
        self,
        *,
        content: str,
        namespace: str,
        metadata: dict[str, Any] | None = None,
    ) -> UUID:
        ...

    async def retrieve_memory(
        self,
        *,
        memory_id: UUID,
        namespace: str,
    ) -> MemoryRecord | None:
        ...

    async def update_memory(
        self,
        *,
        memory_id: UUID,
        namespace: str,
        content: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        ...

    async def delete_memory(
        self,
        *,
        memory_id: UUID,
        namespace: str,
    ) -> bool:
        ...

    async def search_memory(
        self,
        *,
        query: str,
        namespace: str,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        ...


class InMemoryMemoryManager(InMemoryProvider):
    """Backward-compatible alias for the default provider."""


_memory_singleton: MemoryManager | None = None


def _resolve_backend_name(*, user_id: str | None = None) -> str:
    settings = get_settings()
    backend = str(getattr(settings, "memory_backend", "in_memory") or "in_memory").strip().lower()

    if backend in {"", "auto", "default"}:
        return "in_memory"

    if backend == "cognee":
        provider = CogneeProvider(user_id=user_id)
        return "cognee" if provider.is_available() else "in_memory"

    if backend in {"future_graph", "future_nvidia"}:
        return backend

    return "in_memory"


def get_memory_manager(*, user_id: str | None = None) -> MemoryManager:
    """Return a process-wide :class:`MemoryManager` instance."""
    global _memory_singleton  # noqa: PLW0603
    if _memory_singleton is not None:
        return _memory_singleton

    backend = _resolve_backend_name(user_id=user_id)
    try:
        if backend == "cognee":
            _memory_singleton = CogneeProvider(user_id=user_id)
            logger.info("memory.manager.selected", backend="cognee")
        elif backend == "future_graph":
            _memory_singleton = FutureGraphProvider(user_id=user_id)
            logger.info("memory.manager.selected", backend="future_graph")
        elif backend == "future_nvidia":
            _memory_singleton = FutureNvidiaMemoryProvider(user_id=user_id)
            logger.info("memory.manager.selected", backend="future_nvidia")
        else:
            _memory_singleton = InMemoryMemoryManager(user_id=user_id)
            logger.info("memory.manager.selected", backend="in_memory")
    except Exception as exc:  # noqa: BLE001
        logger.warning("memory.manager.init_failed", error=str(exc), backend=backend)
        _memory_singleton = InMemoryMemoryManager(user_id=user_id)
        logger.warning("memory.manager.selected", backend="in_memory")

    return _memory_singleton
