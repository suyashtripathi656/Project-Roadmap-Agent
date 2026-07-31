"""Agent state definition for the Project Roadmap Agent."""

import operator
from typing import Annotated, Any, TypedDict


class RoadmapState(TypedDict):
    """Full state for the roadmap generation agent graph.

    This TypedDict is the single source of truth flowing through every
    LangGraph node.  Keys are grouped by the pipeline stage that owns them.
    """

    # ── Inputs ───────────────────────────────────────────────────────────
    project_title: str
    project_description: str

    # ── Clarification (single-shot) ──────────────────────────────────────
    skip_clarify: bool
    needs_clarification: bool
    clarification_questions: list[dict[str, Any]]  # [{"question": "...", "options": ["..."]}]

    # ── Classification ───────────────────────────────────────────────────
    project_type: str  # e.g. "web_app", "ml_pipeline", …
    project_metadata: dict[str, Any]  # skill_level, timeline, tech_stack, …

    # ── Research ─────────────────────────────────────────────────────────
    # Uses operator.add reducer so multiple search results accumulate
    # across successive calls to the research node.
    research_results: Annotated[list[str], operator.add]

    # ── Decomposition & Self-check ───────────────────────────────────────
    roadmap: dict[str, Any]  # structured JSON matching the output schema
    revision_feedback: str  # critique from self_check
    revision_needed: bool  # routing flag
    revision_count: int  # guards the loop (max 1 revision)

    # ── Final output ─────────────────────────────────────────────────────
    formatted_output: str  # rendered markdown for the frontend
