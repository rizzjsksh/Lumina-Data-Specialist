"""Context variables used to propagate per-request state without explicit
parameter passing. These thread-scoped values survive across awaits.
"""

from __future__ import annotations

import contextvars
from typing import Any

# Correlates logs within a single HTTP request.
request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default=""
)

# Carries the authenticated user's id, when available.
user_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "user_id", default=""
)

# Carries the active organization id for multi-tenant routing.
tenant_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "tenant_id", default=""
)

# Arbitrary extra context for structured log enrichment.
# NOTE: ContextVar does not accept a ``default_factory`` (unlike dataclasses),
# and a mutable ``dict`` default would be shared across contexts. We use
# ``default=None`` and resolve to an empty dict at access time via the helper
# below.
extra_log_ctx: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "extra_log", default=None
)


def get_extra_log_ctx() -> dict[str, Any]:
    """Return the current extra log context, initialising an empty dict lazily.

    Using a helper (instead of a mutable default) avoids the classic
    shared-mutable-default bug across concurrent requests.
    """
    value = extra_log_ctx.get()
    if value is None:
        value = {}
        extra_log_ctx.set(value)
    return value


def set_request_context(
    *, request_id: str | None = None, user_id: str | None = None,
    tenant_id: str | None = None,
) -> None:
    """Convenience helper to set multiple context values at once."""
    if request_id is not None:
        request_id_ctx.set(request_id)
    if user_id is not None:
        user_id_ctx.set(user_id)
    if tenant_id is not None:
        tenant_id_ctx.set(tenant_id)
