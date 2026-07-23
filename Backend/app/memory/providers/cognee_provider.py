from __future__ import annotations

import importlib.util
import uuid
from typing import Any
from uuid import UUID

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CogneeProvider:
    """Optional Cognee-backed provider loaded lazily when the plugin is installed."""

    def __init__(self, *, user_id: str | None = None) -> None:
        self._user_id = user_id or "default"
        self._ready = False
        self._cognee = None
        self._settings = get_settings()

    def is_available(self) -> bool:
        return importlib.util.find_spec("cognee") is not None

    async def _ensure_ready(self) -> None:
        if self._ready:
            return
        try:
            import cognee  # noqa: PLC0415 - lazy
            from cognee.modules.engine.operations.setup import setup  # noqa: PLC0415

            self._cognee = cognee
            await setup()
            self._ready = True
            logger.info("memory.cognee.ready", user_id=self._user_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("memory.cognee.init_failed", error=str(exc))
            self._ready = False

    def _dataset_name(self, namespace: str) -> str:
        prefix = self._settings.cognee_dataset_prefix
        if namespace.startswith(prefix):
            return namespace
        return f"{prefix}{namespace}"

    async def _resolve_user(self) -> Any:
        from cognee.modules.users.methods import get_default_user  # noqa: PLC0415

        return await get_default_user()

    def _to_memory_records(self, results: list[Any], namespace: str) -> list[Any]:
        from app.memory.memory import MemoryRecord

        records: list[Any] = []
        for r in results:
            content = getattr(r, "content", None) or getattr(r, "text", "") or str(r)
            metadata = getattr(r, "metadata", {}) or {}
            score = getattr(r, "score", None)
            mem_id = metadata.get("id") or metadata.get("memory_id") or uuid.uuid4()
            if isinstance(mem_id, str):
                try:
                    mem_id = UUID(mem_id)
                except ValueError:
                    mem_id = uuid.uuid4()
            records.append(
                MemoryRecord(
                    id=mem_id,
                    content=content,
                    metadata={**metadata, "namespace": namespace},
                    score=score,
                )
            )
        return records

    async def store_memory(
        self,
        *,
        content: str,
        namespace: str,
        metadata: dict[str, Any] | None = None,
    ) -> UUID:
        await self._ensure_ready()
        if not self._ready:
            return uuid.uuid4()

        dataset = self._dataset_name(namespace)
        user = await self._resolve_user()

        try:
            result = await self._cognee.remember(
                data=content,
                dataset_name=dataset,
                user=user,
                metadata=metadata,
                self_improvement=self._settings.cognee_auto_cognify,
            )
            mem_id = getattr(result, "dataset_id", None) or uuid.uuid4()
            if isinstance(mem_id, str):
                mem_id = UUID(mem_id)
            logger.debug("memory.cognee.stored", dataset=dataset, memory_id=str(mem_id))
            return mem_id
        except Exception as exc:  # noqa: BLE001
            logger.warning("memory.cognee.store_failed", dataset=dataset, error=str(exc))
            return uuid.uuid4()

    async def retrieve_memory(self, *, memory_id: UUID, namespace: str) -> Any | None:
        await self._ensure_ready()
        if not self._ready:
            return None

        dataset = self._dataset_name(namespace)
        user = await self._resolve_user()

        try:
            results = await self._cognee.recall(
                query_text=f"id:{memory_id}",
                datasets=[dataset],
                top_k=1,
                user=user,
                query_type="CHUNKS",
            )
            if results:
                return self._to_memory_records(results, namespace)[0]
            return None
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "memory.cognee.retrieve_failed", dataset=dataset, error=str(exc)
            )
            return None

    async def update_memory(
        self,
        *,
        memory_id: UUID,
        namespace: str,
        content: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        await self._ensure_ready()
        if not self._ready:
            return False

        dataset = self._dataset_name(namespace)
        user = await self._resolve_user()

        try:
            await self._cognee.update(
                data_id=memory_id,
                data=content or "",
                dataset_id=dataset,
                user=user,
                metadata=metadata,
            )
            logger.debug("memory.cognee.updated", dataset=dataset, memory_id=str(memory_id))
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "memory.cognee.update_failed", dataset=dataset, error=str(exc)
            )
            return False

    async def delete_memory(self, *, memory_id: UUID, namespace: str) -> bool:
        await self._ensure_ready()
        if not self._ready:
            return False

        dataset = self._dataset_name(namespace)
        user = await self._resolve_user()

        try:
            await self._cognee.forget(
                data_id=memory_id,
                dataset=dataset,
                user=user,
            )
            logger.debug("memory.cognee.deleted", dataset=dataset, memory_id=str(memory_id))
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "memory.cognee.delete_failed", dataset=dataset, error=str(exc)
            )
            return False

    async def search_memory(
        self, *, query: str, namespace: str, limit: int = 5
    ) -> list[Any]:
        await self._ensure_ready()
        if not self._ready:
            return []

        dataset = self._dataset_name(namespace)
        user = await self._resolve_user()

        try:
            results = await self._cognee.recall(
                query_text=query,
                datasets=[dataset],
                top_k=limit,
                user=user,
                query_type=self._settings.cognee_search_type,
            )
            return self._to_memory_records(results, namespace)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "memory.cognee.search_failed", dataset=dataset, query=query[:100], error=str(exc)
            )
            return []
