"""LangGraph workflow for Agent 2."""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from .nodes import (
    analyze_case,
    fetch_context,
    format_output,
    generate_plan,
    increment_attempt,
    prepare_payload,
    should_retry,
    should_retry_generate,
    submit_plan,
    validate_plan,
)
from .state import AgentState, GraphConfig


def create_graph(config: GraphConfig | None = None) -> StateGraph:
    """Create the Agent 2 plan generation workflow graph."""
    if config is None:
        config = GraphConfig()

    workflow = StateGraph(AgentState, config=config)

    # Nodes
    workflow.add_node("fetch_context", fetch_context)
    workflow.add_node("prepare_payload", prepare_payload)
    workflow.add_node("analyze_case", lambda s: analyze_case(s, config))
    workflow.add_node("generate_plan", lambda s: generate_plan(s, config))
    workflow.add_node("validate_plan", validate_plan)
    workflow.add_node("submit_plan", submit_plan)
    workflow.add_node("format_output", format_output)
    workflow.add_node("increment_attempt", increment_attempt)

    # Edges - main flow
    workflow.set_entry_point("fetch_context")
    workflow.add_edge("fetch_context", "prepare_payload")
    workflow.add_edge("prepare_payload", "analyze_case")
    workflow.add_edge("analyze_case", "generate_plan")

    # Conditional: retry on generation failure (max 2 retries)
    workflow.add_conditional_edges(
        "generate_plan",
        should_retry_generate,
        {
            "validate": "validate_plan",
            "retry": "increment_attempt",
            "fail": END,
        },
    )

    workflow.add_edge("increment_attempt", "generate_plan")

    # Conditional: retry on validation failure (max 2 retries)
    workflow.add_conditional_edges(
        "validate_plan",
        should_retry,
        {
            "success": "submit_plan",
            "retry": "increment_attempt",
            "fail": END,
        },
    )

    workflow.add_edge("increment_attempt", "generate_plan")

    # Submit and format
    workflow.add_edge("submit_plan", "format_output")
    workflow.add_edge("format_output", END)

    # Compile with memory for debugging
    return workflow.compile(checkpointer=MemorySaver())


# Default graph instance
_default_graph = None


def get_graph(config: GraphConfig | None = None):
    """Get or create default graph instance."""
    global _default_graph
    if _default_graph is None:
        _default_graph = create_graph(config)
    return _default_graph


async def run_workflow(case_id: str, config: GraphConfig | None = None) -> dict:
    """Run the full plan generation workflow for a case."""
    graph = get_graph(config)

    initial_state = AgentState(
        case_id=case_id,
        max_attempts=config.max_retries if config else 2,
        model_version="agent2-gemini-0.1",
    )

    result = await graph.ainvoke(initial_state)

    if "plan_dict" in result:
        return result["plan_dict"]

    error = result.get("last_error", "Unknown error")
    attempts = result.get("attempt", 0)
    raise RuntimeError(f"Agent 2 workflow failed after {attempts} attempts: {error}")