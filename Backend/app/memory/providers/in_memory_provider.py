from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID


class InMemoryProvider:
    """Pure-Python memory provider used as the default runtime backend."""

    def __init__(self, *, user_id: str | None = None) -> None:
        self._user_id = user_id or "default"
        self._store: dict[str, dict[UUID, Any]] = {}

    async def store_memory(
        self,
        *,
        content: str,
        namespace: str,
        metadata: dict[str, Any] | None = None,
    ) -> UUID:
        from app.memory.memory import MemoryRecord

        memory_id = uuid.uuid4()
        rec = MemoryRecord(id=memory_id, content=content, metadata=metadata or {})
        self._store.setdefault(namespace, {})[memory_id] = rec
        return memory_id

    async def retrieve_memory(
        self, *, memory_id: UUID, namespace: str
    ) -> Any | None:
        from app.memory.memory import MemoryRecord

        return self._store.get(namespace, {}).get(memory_id)

    async def update_memory(
        self,
        *,
        memory_id: UUID,
        namespace: str,
        content: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        from app.memory.memory import MemoryRecord

        rec = self._store.get(namespace, {}).get(memory_id)
        if rec is None:
            return False
        if content is not None:
            rec.content = content
        if metadata is not None:
            rec.metadata.update(metadata)
        return True

    async def delete_memory(self, *, memory_id: UUID, namespace: str) -> bool:
        return self._store.get(namespace, {}).pop(memory_id, None) is not None

    async def search_memory(
        self, *, query: str, namespace: str, limit: int = 5
    ) -> list[Any]:
        from app.memory.memory import MemoryRecord

        ns = self._store.get(namespace, {})
        ranked: list[Any] = []
        for rec in ns.values():
            score = _simple_overlap(query, rec.content)
            ranked.append(
                MemoryRecord(id=rec.id, content=rec.content, metadata=rec.metadata, score=score)
            )
        ranked.sort(key=lambda r: r.score or 0, reverse=True)
        return ranked[:limit]


def _simple_overlap(a: str, b: str) -> float:
    sa, sb = set(a.lower().split()), set(b.lower().split())
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0
