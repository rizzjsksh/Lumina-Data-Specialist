from __future__ import annotations

from app.memory.providers.in_memory_provider import InMemoryProvider


class FutureGraphProvider(InMemoryProvider):
    """Placeholder provider for a future graph-backed memory backend."""

    def __init__(self, *, user_id: str | None = None) -> None:
        super().__init__(user_id=user_id)
        self.backend_name = "future_graph"


class FutureNvidiaMemoryProvider(InMemoryProvider):
    """Placeholder provider for a future NVIDIA memory backend."""

    def __init__(self, *, user_id: str | None = None) -> None:
        super().__init__(user_id=user_id)
        self.backend_name = "future_nvidia"
