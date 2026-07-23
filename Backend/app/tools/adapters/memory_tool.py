"""Memory Tool — persist and retrieve agent memories.

Category: memory · Capabilities: memory_store, memory_retrieve

This tool is the bridge for specialist agents that want to remember
information across turns. It delegates to the platform
:class:`~app.memory.memory.MemoryManager` via its factory.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import Field

from app.tools.adapters._placeholder import PlaceholderTool
from app.tools.base import ToolInput, ToolOutput


class MemoryInput(ToolInput):
    action: str = Field(..., description="store | retrieve | search | delete | update")
    content: str | None = Field(default=None, description="Required for store/update.")
    query: str | None = Field(default=None, description="Required for search.")
    memory_id: str | None = Field(default=None, description="Required for retrieve/delete/update.")
    namespace: str = Field(default="default", description="Cognee dataset / tenant scope.")
    limit: int = Field(default=5, ge=1, le=50)


class MemoryTool(PlaceholderTool):
    tool_id = "memory_tool"
    name = "Memory Tool"
    description = "Store, retrieve, search, update, and delete agent memories."
    category = "memory"
    version = "0.1.0"
    timeout = 15.0
    retry_limit = 1
    input_schema = MemoryInput

    async def _placeholder_execute(
        self, params: MemoryInput, *, context: dict[str, Any]
    ) -> Any:
        from app.memory.memory import get_memory_manager

        manager = get_memory_manager()

        match params.action:
            case "store":
                mem_id = await manager.store_memory(
                    content=params.content or "",
                    namespace=params.namespace,
                    metadata={"session_id": context.get("session_id")},
                )
                return {"memory_id": str(mem_id)}

            case "retrieve":
                return await manager.retrieve_memory(
                    memory_id=UUID(params.memory_id),
                    namespace=params.namespace,
                )

            case "search":
                hits = await manager.search_memory(
                    query=params.query or "",
                    namespace=params.namespace,
                    limit=params.limit,
                )
                return [h.__dict__ if hasattr(h, "__dict__") else str(h) for h in hits]

            case "delete":
                success = await manager.delete_memory(
                    memory_id=UUID(params.memory_id),
                    namespace=params.namespace,
                )
                return {"deleted": success}

            case "update":
                success = await manager.update_memory(
                    memory_id=UUID(params.memory_id),
                    namespace=params.namespace,
                    content=params.content,
                )
                return {"updated": success}

            case _:
                return {"error": f"Unknown action: {params.action}"}
