"""State and task structures for the hierarchical multi-agent graph.

Two layers of state live here:

1. :class:`AgentState` — the supervisor's working memory, threaded through every
   LangGraph node.
2. :class:`TaskTicket` — a serializable sub-task handed to a specialized agent.
   Each ticket records its assigned specialist, status, retry count, and the
   result once it returns.

The types are plain ``TypedDict`` / ``dataclass`` so they serialize cleanly
(no Pydantic runtime required) and stay cacheable in :class:`MemoryManager`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Annotated, Any, TypedDict
from uuid import UUID

from langgraph.graph.message import add_messages


# --------------------------------------------------------------------------- #
# Task lifecycle
# --------------------------------------------------------------------------- #


class TaskStatus(str, Enum):
    """States a TaskTicket can occupy."""

    PENDING = "pending"
    ROUTED = "routed"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class TaskTicket:
    """A unit of work the Supervisor hands to a specialized agent.

    Every ticket is identified by ``task_id`` and carries its full lifecycle
    back in the supervisor state. Failures are not thrown — they set
    ``status = FAILED`` and populate ``error`` so the Reflection node can decide
    whether to retry.
    """

    task_id: UUID
    description: str
    intent: str                      # short label, e.g. "sql_query"
    assigned_agent: str             # name of the specialized agent
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    retries: int = 0
    max_retries: int = 2
    error: str | None = None
    reflection_notes: str | None = None


# --------------------------------------------------------------------------- #
# Supervisor state
# --------------------------------------------------------------------------- #


class AgentState(TypedDict, total=False):
    """Mutable state shared by every LangGraph node.

    All fields are optional (``total=False``) so a node can return a partial
    dict and LangGraph merges it. ``messages`` is the only reducer-annotated
    field — it auto-appends so each node can simply emit new messages.
    """

    # ---- Conversation ----
    messages: Annotated[list, add_messages]

    # ---- Tenant / session ----
    organization_id: str
    user_id: str
    session_id: str

    # ---- Supervisor working set ----
    user_intent: str | None
    plan: list[str]                  # ordered execution plan (human-readable)
    tasks: list[dict[str, Any]]     # serialised TaskTickets
    current_task_index: int
    selected_agent: str | None       # next agent name (Task Router output)

    # ---- Memory ----
    retrieved_memory: list[dict[str, Any]]
    memory_ids_to_store: list[str]

    # ---- Model routing ----
    provider: str | None
    model_name: str | None

    # ---- Results & response ----
    agent_results: dict[str, Any]    # keyed by task_id
    combined_results: str | None
    reflection_passed: bool
    reflection_notes: str | None
    retry_count: int

    # ---- Final output ----
    answer: str | None
    next_node: str | None

    # ---- Errors ----
    last_error: str | None


def initial_state(
    *,
    message: str,
    organization_id: UUID,
    user_id: UUID,
    session_id: UUID,
) -> AgentState:
    """Build the seed state for a fresh run."""
    return {
        "messages": [{"role": "user", "content": message}],
        "organization_id": str(organization_id),
        "user_id": str(user_id),
        "session_id": str(session_id),
        "plan": [],
        "tasks": [],
        "current_task_index": 0,
        "selected_agent": None,
        "retrieved_memory": [],
        "memory_ids_to_store": [],
        "provider": None,
        "model_name": None,
        "agent_results": {},
        "combined_results": None,
        "reflection_passed": False,
        "reflection_notes": None,
        "retry_count": 0,
        "answer": None,
        "next_node": None,
        "last_error": None,
    }
