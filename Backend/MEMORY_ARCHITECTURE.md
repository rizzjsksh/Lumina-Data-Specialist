# Memory Architecture

## MemoryManager

The backend exposes a stable `MemoryManager` protocol through [app/memory/memory.py](app/memory/memory.py). The Supervisor and tool adapters depend on this interface rather than any concrete backend.

## Provider Pattern

Memory implementations are now organized under [app/memory/providers](app/memory/providers):

- `InMemoryProvider`: default provider used when no optional backend is configured.
- `CogneeProvider`: optional provider that is loaded lazily when the `cognee` package is installed.
- `FutureGraphProvider`: placeholder for a future graph-backed implementation.
- `FutureNvidiaMemoryProvider`: placeholder for a future NVIDIA-backed implementation.

The `MemoryManager` factory selects a provider from configuration and falls back to the in-memory implementation whenever the requested backend is unavailable.

## Plugin Architecture

The core backend uses dependency inversion for memory. Optional integrations live under [app/plugins](app/plugins):

- [app/plugins/memory](app/plugins/memory)
- [app/plugins/cognee](app/plugins/cognee)

The core application does not import plugin modules during startup. Optional plugins can be installed later without changing the core runtime contract.

## Future Cognee Integration

Cognee remains an optional provider. If the package is installed later, the backend can switch to it by setting `memory_backend=cognee` in configuration.

## Future NVIDIA Memory Integration

A future NVIDIA-backed provider can be introduced by extending the provider package and wiring a new selection branch in the manager factory.

## Future Graph Database Integration

A future graph database provider can follow the same pattern: implement the provider interface and register it behind configuration so the Supervisor and tools keep using the same `MemoryManager` contract.
