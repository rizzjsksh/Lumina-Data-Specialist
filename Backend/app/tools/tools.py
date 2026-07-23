"""Backward-compatibility shim for the new Tool Registry subsystem.

The original module exposed a flat ``list_tools()`` and ``get_tool()``
function set used by ``app.api.routers.tools``. The new architecture moves
all tool state into :class:`app.tools.registry.ToolRegistry` and all
invocation through :class:`app.tools.manager.ToolManager`.

This file simply re-exports the compatible surface so the FastAPI layer
needs no edits.
"""

from __future__ import annotations

from typing import Any

from app.tools.bootstrap import register_all_tools
from app.tools.manager import get_tool_manager


def list_tools() -> list[dict[str, Any]]:
    """Return tool metadata for the ``/tools`` API endpoint.

    Lazily bootstraps the registry on first call so test clients that
    don't run the lifespan still see tools.
    """
    manager = get_tool_manager()
    if len(manager.list_tools()) == 0:
        register_all_tools()
    return [
        {
            "name": t.name,
            "description": t.description,
            "enabled": True,
        }
        for t in manager.list_tools()
    ]


def get_tool(name: str) -> Any:
    """Look up a tool by display name.

    Returns the :class:`~app.tools.schemas.ToolMetadata` or raises
    :class:`KeyError`.
    """
    for t in get_tool_manager().list_tools():
        if t.name == name or t.tool_id == name:
            return t
    raise KeyError(f"Tool '{name}' not found")
