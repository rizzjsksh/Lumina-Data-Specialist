from types import SimpleNamespace

from app.memory.memory import get_memory_manager
from app.memory.providers import (
    FutureGraphProvider,
    FutureNvidiaMemoryProvider,
    InMemoryProvider,
)


def test_manager_defaults_to_in_memory_provider(monkeypatch):
    monkeypatch.setattr("app.memory.memory._memory_singleton", None, raising=False)
    monkeypatch.setattr(
        "app.memory.memory.get_settings",
        lambda: SimpleNamespace(memory_backend="in_memory"),
    )

    manager = get_memory_manager()

    assert isinstance(manager, InMemoryProvider)


def test_manager_uses_placeholder_providers_for_future_backends(monkeypatch):
    monkeypatch.setattr("app.memory.memory._memory_singleton", None, raising=False)
    monkeypatch.setattr(
        "app.memory.memory.get_settings",
        lambda: SimpleNamespace(memory_backend="future_graph"),
    )

    manager = get_memory_manager()

    assert isinstance(manager, FutureGraphProvider)

    monkeypatch.setattr(
        "app.memory.memory.get_settings",
        lambda: SimpleNamespace(memory_backend="future_nvidia"),
    )
    monkeypatch.setattr("app.memory.memory._memory_singleton", None, raising=False)

    manager = get_memory_manager()

    assert isinstance(manager, FutureNvidiaMemoryProvider)
