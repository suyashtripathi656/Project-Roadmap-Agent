"""LangGraph state graph builder for the Project Roadmap Agent.

Wires all nodes together with two conditional edges:
1. After clarify  → route to END (return question) or classify
2. After self_check → route to decompose (revise) or format_output
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from agent.nodes.clarify import clarify
from agent.nodes.classify import classify_project
from agent.nodes.decompose import decompose
from agent.nodes.output import format_output
from agent.nodes.parse import parse_input
from agent.nodes.research import research
from agent.nodes.self_check import self_check
from agent.state import RoadmapState


# ── Router functions ─────────────────────────────────────────────────────

def route_clarify(state: RoadmapState) -> str:
    """After the clarify node, decide whether to ask the user or proceed.

    If clarification is needed, the graph terminates — the API layer
    reads needs_clarification=True from the final state and returns
    the question to the frontend.
    """
    if state.get("needs_clarification", False):
        return "needs_clarification"
    return "ready"


def route_self_check(state: RoadmapState) -> str:
    """After self_check, decide whether to revise or finalise.

    Allows at most 1 revision loop (so decompose runs max 2 times).
    """
    if (
        state.get("revision_needed", False)
        and state.get("revision_count", 0) < 2
    ):
        return "revise"
    return "approved"


# ── Graph construction ───────────────────────────────────────────────────

def build_graph() -> StateGraph:
    """Construct and return the compiled roadmap agent graph."""
    builder = StateGraph(RoadmapState)

    # Register nodes
    builder.add_node("parse_input", parse_input)
    builder.add_node("clarify", clarify)
    builder.add_node("classify_project", classify_project)
    builder.add_node("research", research)
    builder.add_node("decompose", decompose)
    builder.add_node("self_check", self_check)
    builder.add_node("format_output", format_output)

    # ── Edges ────────────────────────────────────────────────────────
    # Linear: START → parse → clarify
    builder.add_edge(START, "parse_input")
    builder.add_edge("parse_input", "clarify")

    # Conditional: clarify → END (question) or classify
    builder.add_conditional_edges(
        "clarify",
        route_clarify,
        {
            "needs_clarification": END,   # graph exits; API returns question
            "ready": "classify_project",
        },
    )

    # Linear: classify → research → decompose
    builder.add_edge("classify_project", "research")
    builder.add_edge("research", "decompose")

    # Linear: decompose → self_check
    builder.add_edge("decompose", "self_check")

    # Conditional: self_check → decompose (revise) or format_output
    builder.add_conditional_edges(
        "self_check",
        route_self_check,
        {
            "revise": "decompose",
            "approved": "format_output",
        },
    )

    # Linear: format_output → END
    builder.add_edge("format_output", END)

    return builder.compile()


# Pre-built graph instance for import
roadmap_graph = build_graph()
