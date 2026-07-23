"""Backward-compatible launcher.

The original single-graph implementation has been replaced by the
hierarchical multi-agent architecture in :mod:`app.agents.graph`. This module
now re-exports the public launcher so existing imports
(``from app.agents.data_agent import run_agent, build_data_agent_graph``)
keep working without touching callers, including ``ChatService``.
"""

from __future__ import annotations

from app.agents.graph import build_supervisor_graph as build_data_agent_graph
from app.agents.graph import run_agent
from app.agents.graph import supervisor_graph as data_agent

__all__ = ["run_agent", "build_data_agent_graph", "data_agent"]
