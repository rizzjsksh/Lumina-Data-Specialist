"""Supervisor — the LangGraph orchestration layer.

The supervisor owns the high-level loop:

1. **Planner**             — understand user intent, produce a high-level plan.
2. **Task Decomposer**     — break the plan into concrete :class:`TaskTicket`s.
3. **Memory Manager node** — retrieve prior memories relevant to the request.
4. **Model Router node**   — resolve and pre-warm the tenant's configured LLM.
5. **Task Router**         — for each task, choose the specialized agent and
   dispatch. Aggregates outputs into state.
6. **Reflection**          — review outputs against the plan; decide retry vs.
   proceed.
7. **Response Builder**    — combine results into the final user-facing answer;
   store a memory snapshot.
8. **Error Recovery**      — centralised handler reached whenever a node raises
   an :class:`LLMError`; decides whether to retry the current task or to fall
   back to a degraded response.

The wiring itself lives in ``app.agents.graph`` to keep ``supervisor.py``
focused on node behaviour.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID, uuid4

from app.agents.model_router import model_router
from app.agents.specialists import dispatch, list_specialists
from app.agents.specialists import run_llm  # noqa: F401  (re-exported for tests)
from app.agents.state import AgentState, TaskTicket, TaskStatus
from app.core.exceptions import AuthorizationError, LLMError
from app.core.logging import get_logger
from app.memory.memory import get_memory_manager
from app.platform.supervisor_integration import dispatch_with_capability_check

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _last_user_message(state: AgentState) -> str:
    msgs = state.get("messages", [])
    for m in reversed(msgs):
        role = m.get("role") if isinstance(m, dict) else getattr(m, "role", None)
        if role == "user":
            content = m.get("content") if isinstance(m, dict) else getattr(m, "content", "")
            return content or ""
    return ""


def _serialize_task(task: TaskTicket) -> dict[str, Any]:
    return {
        "task_id": str(task.task_id),
        "description": task.description,
        "intent": task.intent,
        "assigned_agent": task.assigned_agent,
        "status": task.status.value,
        "retries": task.retries,
        "error": task.error,
        "reflection_notes": task.reflection_notes,
        "outputs": task.outputs,
    }


def _parse_tasks(payload: str) -> list[dict[str, Any]]:
    """Best-effort parse of an LLM-produced JSON task list."""
    try:
        data = json.loads(payload)
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "tasks" in data:
            return data["tasks"]
    except json.JSONDecodeError:
        logger.warning("supervisor.tasks.unparseable", payload=payload[:200])
    return []


# --------------------------------------------------------------------------- #
# Nodes
# --------------------------------------------------------------------------- #


async def planner_node(state: AgentState) -> dict[str, Any]:
    """Understand user intent and produce a high-level plan.

    Calls the tenant's configured model with a planning prompt that includes
    the catalogue of available specialists so the model can suggest which
    agents will be needed.
    """
    user_msg = _last_user_message(state)
    specialists = "\n".join(
        f"- {s['name']}: {s['description']}" for s in list_specialists()
    )
    system = (
        "You are the Supervisor Planner. Given the user's request and the list "
        "of specialized agents, return a JSON object with two keys:\n"
        '  "intent": short label for the user intent,\n'
        '  "plan": list of short human-readable steps.\n'
        f"Specialized agents:\n{specialists}"
    )
    user = f"User request:\n{user_msg}"
    raw = await run_llm(state, system, user)

    intent, plan = "unknown", [user_msg]
    try:
        parsed = json.loads(raw)
        intent = parsed.get("intent", intent)
        plan = parsed.get("plan", plan)
    except json.JSONDecodeError:
        logger.warning("planner.unparseable", raw=raw[:200])

    logger.info("supervisor.planned", intent=intent, steps=len(plan))
    return {"user_intent": intent, "plan": plan}


async def task_decomposer_node(state: AgentState) -> dict[str, Any]:
    """Translate the plan into concrete :class:`TaskTicket`s.

    Each decomposed task references an ``assigned_agent`` from the specialist
    registry. Tickets are stored in state as plain dicts for LangGraph
    serializability.
    """
    plan = state.get("plan", [])
    specialists = "\n".join(f"- {s['name']}" for s in list_specialists())
    system = (
        "You are the Task Decomposer. Given a plan, produce a JSON array of "
        'objects with keys "description" and "assigned_agent". The '
        f"assigned_agent must be one of:\n{specialists}"
    )
    user = "Plan:\n" + "\n".join(f"- {step}" for step in plan)
    raw = await run_llm(state, system, user)

    parsed = _parse_tasks(raw)
    tasks: list[dict[str, Any]] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        task = TaskTicket(
            task_id=uuid4(),
            description=item.get("description", ""),
            intent=item.get("intent", state.get("user_intent", "task")),
            assigned_agent=item.get("assigned_agent", "research_agent"),
        )
        tasks.append(_serialize_task(task))

    if not tasks:
        # Fallback: a single research task so the pipeline still produces an answer.
        task = TaskTicket(
            task_id=uuid4(),
            description=_last_user_message(state),
            intent=state.get("user_intent", "research"),
            assigned_agent="research_agent",
        )
        tasks.append(_serialize_task(task))

    logger.info("supervisor.decomposed", tasks=len(tasks))
    return {"tasks": tasks, "current_task_index": 0}


async def memory_manager_node(state: AgentState) -> dict[str, Any]:
    """Retrieve relevant memories for the current session/tenant.

    The memory namespace is the ``organization_id`` so memories remain
    tenant-scoped. We never let memory failures break the run.
    """
    namespace = state.get("organization_id", "default")
    query = _last_user_message(state)
    try:
        manager = get_memory_manager()
        hits = await manager.search_memory(query=query, namespace=namespace, limit=5)
        retrieved = [
            {"id": str(h.id), "content": h.content, "score": h.score}
            for h in hits
        ]
        logger.info("supervisor.memory_retrieved", hits=len(retrieved))
        return {"retrieved_memory": retrieved}
    except Exception as exc:  # noqa: BLE001
        logger.warning("supervisor.memory_failed", error=str(exc))
        return {"retrieved_memory": []}


async def model_router_node(state: AgentState) -> dict[str, Any]:
    """Resolve and pre-warm the tenant's configured LLM.

    The ModelRouter caches built LangChain chat models by
    ``(provider, model_name, temperature)``, so this node mostly establishes
    the model exists for the run and records which one was selected.
    """
    try:
        org_id = UUID(state.get("organization_id", ""))
    except ValueError as exc:
        raise LLMError("Invalid organization_id for model routing") from exc

    cfg = await model_router.resolve_config(org_id)
    # Eagerly build to surface build errors here, before dispatch.
    await model_router.get_model(org_id)
    return {"provider": cfg.provider, "model_name": cfg.model_name}


async def task_router_node(state: AgentState) -> dict[str, Any]:
    """Dispatch each task to its assigned specialist and aggregate outputs.

    Tasks run sequentially — this is intentional for clarity and audit; a
    parallel upgrade is a follow-on. Failures are captured per-task so
    Reflection can decide on retries.
    """
    tasks_raw = state.get("tasks", [])
    results: dict[str, Any] = {}

    for index, raw in enumerate(tasks_raw):
        task = TaskTicket(
            task_id=UUID(raw["task_id"]),
            description=raw["description"],
            intent=raw.get("intent", "task"),
            assigned_agent=raw["assigned_agent"],
            retries=raw.get("retries", 0),
            max_retries=raw.get("max_retries", 2),
        )
        state["current_task_index"] = index
        try:
            outputs, _msg = await dispatch_with_capability_check(task, state)
            results[str(task.task_id)] = {
                "agent": task.assigned_agent,
                "outputs": outputs,
                "status": TaskStatus.DONE.value,
            }
        except AuthorizationError as exc:
            # Capability check failed - structured error for the user
            logger.warning(
                "supervisor.capability_denied",
                task=str(task.task_id),
                agent=task.assigned_agent,
                error=str(exc),
                details=exc.details,
            )
            results[str(task.task_id)] = {
                "agent": task.assigned_agent,
                "status": TaskStatus.FAILED.value,
                "error": str(exc),
                "error_code": "CAPABILITY_DENIED",
                "details": exc.details,
            }
        except LLMError as exc:
            logger.warning(
                "supervisor.task_failed",
                task=str(task.task_id), agent=task.assigned_agent, error=str(exc),
            )
            results[str(task.task_id)] = {
                "agent": task.assigned_agent,
                "status": TaskStatus.FAILED.value,
                "error": str(exc),
            }
        # Persist updated task into state.
        raw["status"] = task.status.value
        raw["outputs"] = task.outputs
        raw["error"] = task.error

    return {"agent_results": results, "current_task_index": len(tasks_raw)}


async def reflection_node(state: AgentState) -> dict[str, Any]:
    """Review the agent results against the original plan.

    Returns ``reflection_passed = True`` if every task is done; ``False`` if any
    failed and have remaining retries. The graph routes accordingly.
    """
    results = state.get("agent_results", {})
    failed = [r for r in results.values() if r.get("status") == TaskStatus.FAILED.value]

    if not failed:
        return {"reflection_passed": True, "reflection_notes": "All tasks succeeded."}

    retry_budget = state.get("retry_count", 0) < 2  # global safety cap
    notes = f"{len(failed)} task(s) failed. Retry budget available: {retry_budget}."
    return {
        "reflection_passed": not retry_budget,  # if no budget, we accept the state
        "reflection_notes": notes,
        "retry_count": state.get("retry_count", 0) + (1 if retry_budget else 0),
    }


async def response_builder_node(state: AgentState) -> dict[str, Any]:
    """Combine agent outputs and retrieved memory into the final answer.

    Also stores a memory snapshot of this turn so future runs can recall it.
    """
    user_msg = _last_user_message(state)
    payload = json.dumps(
        {
            "intent": state.get("user_intent"),
            "results": state.get("agent_results"),
            "memory": state.get("retrieved_memory"),
        },
        default=str,
    )
    system = (
        "You are the Response Builder. Synthesize the specialist outputs into a "
        "single coherent answer for the end user. Be concise and structured."
    )
    answer = await run_llm(state, system, f"User request:\n{user_msg}\n\nContext:\n{payload}")

    # Persist a memory snapshot for the tenant.
    namespace = state.get("organization_id", "default")
    try:
        manager = get_memory_manager()
        await manager.store_memory(
            namespace=namespace,
            content=f"Q: {user_msg}\nA: {answer}",
            metadata={"session_id": state.get("session_id")},
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("response_builder.memory_store_failed", error=str(exc))

    return {"answer": answer, "next_node": "__end__"}


async def error_recovery_node(state: AgentState) -> dict[str, Any]:
    """Handle failure paths.

    Strategy (intentionally small & deterministic):

    * If we still have retry budget, route back to the task router.
    * Otherwise, produce a graceful degraded answer from any partial results,
      prefixed with an apology the user can see in the chat.
    """
    if state.get("retry_count", 0) < 2:
        logger.info("supervisor.retrying")
        return {"next_node": "task_router", "reflection_passed": False}

    logger.warning("supervisor.degraded_response")
    pieces = []
    for tid, res in state.get("agent_results", {}).items():
        if res.get("status") == TaskStatus.DONE.value:
            pieces.append(f"- {res.get('agent')}: {res.get('outputs')}")
    partial = "\n".join(pieces) or "No partial results were available."
    answer = (
        "I was unable to fully complete the analysis due to upstream errors. "
        "Here is what I could gather:\n\n" + partial
    )
    return {"answer": answer, "next_node": "__end__"}


# --------------------------------------------------------------------------- #
# Routing functions (pure: state -> next node name)
# --------------------------------------------------------------------------- #


def route_after_reflection(state: AgentState) -> str:
    """Branch after Reflection: retry on failure, otherwise respond."""
    if state.get("reflection_passed"):
        return "response_builder"
    return "error_recovery"


def route_after_error_recovery(state: AgentState) -> str:
    """After error recovery: retry if requested, otherwise END."""
    target = state.get("next_node")
    if target == "task_router":
        return "task_router"
    return "__end__"
