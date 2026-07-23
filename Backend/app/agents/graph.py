"""LangGraph wiring for the hierarchical multi-agent supervisor.

Topology::

    planner
       v
    task_decomposer
       v
    memory_manager
       v
    model_router
       v
    task_router  <---------+
       v                   |
    reflection             |  (on retryable failure)
       v                   |
    +------------------+   |
    | passed? yes      |---+
    |        no       |---> error_recovery
    +------------------+
       v (yes)
    response_builder
       v
    END

``build_supervisor_graph`` returns a compiled ``StateGraph[AgentState]``.
``run_agent`` is the thin launcher the service layer calls.
"""

from __future__ import annotations

from uuid import UUID

from langgraph.graph import END, StateGraph

from app.agents.state import AgentState, initial_state
from app.agents.supervisor import (
    error_recovery_node,
    memory_manager_node,
    model_router_node,
    planner_node,
    reflection_node,
    response_builder_node,
    route_after_error_recovery,
    route_after_reflection,
    task_decomposer_node,
    task_router_node,
)


def build_supervisor_graph():
    """Construct and compile the supervisor state graph."""
    graph = StateGraph(AgentState)

    # Register nodes.
    graph.add_node("planner", planner_node)
    graph.add_node("task_decomposer", task_decomposer_node)
    graph.add_node("memory_manager", memory_manager_node)
    graph.add_node("model_router", model_router_node)
    graph.add_node("task_router", task_router_node)
    graph.add_node("reflection", reflection_node)
    graph.add_node("response_builder", response_builder_node)
    graph.add_node("error_recovery", error_recovery_node)

    # Linear spine.
    graph.set_entry_point("planner")
    graph.add_edge("planner", "task_decomposer")
    graph.add_edge("task_decomposer", "memory_manager")
    graph.add_edge("memory_manager", "model_router")
    graph.add_edge("model_router", "task_router")
    graph.add_edge("task_router", "reflection")
    graph.add_edge("response_builder", END)

    # Branching edges.
    graph.add_conditional_edges(
        "reflection",
        route_after_reflection,
        {
            "response_builder": "response_builder",
            "error_recovery": "error_recovery",
        },
    )
    graph.add_conditional_edges(
        "error_recovery",
        route_after_error_recovery,
        {
            "task_router": "task_router",
            "__end__": END,
        },
    )

    return graph.compile()


# Module-level compiled supervisor.
supervisor_graph = build_supervisor_graph()


async def run_agent(
    *,
    message: str,
    organization_id: UUID,
    user_id: UUID,
    session_id: UUID,
) -> str:
    """Run the hierarchical supervisor for a single user turn.

    Returns the final answer text. This is the integration point the
    ``ChatService.send_message`` method calls — signature unchanged so the
    service layer does not need any edits.
    """
    state = initial_state(
        message=message,
        organization_id=organization_id,
        user_id=user_id,
        session_id=session_id,
    )
    final_state = await supervisor_graph.ainvoke(state)
    return final_state.get("answer") or ""
