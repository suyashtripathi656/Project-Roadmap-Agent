"""Decompose node — breaks the project into phases and tasks."""

from __future__ import annotations

import json
import os

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import invoke_with_fallback
from agent.state import RoadmapState

_SYSTEM_PROMPT = """\
You are an expert software project planner. Given a project description,
its classification, research findings, and any revision feedback, produce
a detailed, structured development roadmap.

OUTPUT FORMAT — respond with ONLY valid JSON matching this schema exactly:
{
  "project_title": "string",
  "project_type": "string",
  "total_estimated_effort": "string (e.g. '4-6 weeks')",
  "tech_stack": {
    "language": "string",
    "framework": "string",
    "database": "string (optional)",
    "deployment": "string",
    "testing": "string",
    "additional": ["string"]
  },
  "phases": [
    {
      "phase_number": 1,
      "phase_name": "string",
      "estimated_effort": "string (e.g. '2-3 days')",
      "dependencies": [],
      "tasks": [
        {
          "task_id": "1.1",
          "title": "string",
          "description": "string (1-2 sentences)",
          "estimated_hours": 4
        }
      ],
      "key_resources": ["url or resource name"]
    }
  ]
}

PLANNING RULES:
1. Order phases logically: setup → design/data → core build → testing →
   polish → deployment
2. Every phase MUST have 2-6 concrete tasks
3. Dependencies reference earlier phase numbers (e.g. [1] means depends
   on phase 1)
4. Use the RESEARCH FINDINGS to recommend specific, current tools —
   don't guess outdated libraries
5. Effort estimates should be realistic for the stated skill level
6. Always include: testing phase, documentation task, CI/CD setup,
   and deployment phase
7. Phase names should be descriptive (not just "Phase 1")

If REVISION FEEDBACK is provided, address every point in the feedback.

Respond with ONLY the JSON object. No markdown fences, no explanation.
"""


def decompose(state: RoadmapState) -> dict:
    """Break the project into ordered phases with concrete tasks.

    Uses all accumulated context: title, description, classification,
    metadata, research results, and any revision feedback from a
    prior self-check iteration.
    """
    llm_kwargs = {
        "max_tokens": int(os.environ.get("MAX_TOKENS_PER_CALL", "4096")),
        "temperature": 0.3,
    }

    # Build the context block
    metadata = state.get("project_metadata", {})
    research = "\n\n".join(state.get("research_results", []))
    revision = state.get("revision_feedback", "")

    context = (
        f"PROJECT TITLE: {state['project_title']}\n\n"
        f"PROJECT DESCRIPTION: {state['project_description']}\n\n"
        f"PROJECT TYPE: {state.get('project_type', 'other')}\n\n"
        f"SKILL LEVEL: {metadata.get('skill_level', 'intermediate')}\n"
        f"ESTIMATED TIMELINE: {metadata.get('estimated_timeline', 'flexible')}\n"
        f"TECH STACK HINTS: {', '.join(metadata.get('tech_stack_hints', [])) or 'none specified'}\n"
        f"DEPLOYMENT TARGET: {metadata.get('deployment_target', 'not specified')}\n\n"
        f"RESEARCH FINDINGS:\n{research}\n"
    )

    if revision:
        context += f"\n\nREVISION FEEDBACK (address every point):\n{revision}\n"

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=context),
    ]

    response = invoke_with_fallback(messages, **llm_kwargs)
    text = response.content.strip()

    # Try to extract JSON even if Claude wraps it in markdown fences
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (``` markers)
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        roadmap = json.loads(text)
    except json.JSONDecodeError:
        # Fallback — create a minimal valid roadmap
        roadmap = {
            "project_title": state["project_title"],
            "project_type": state.get("project_type", "other"),
            "total_estimated_effort": "Unable to estimate",
            "tech_stack": {},
            "phases": [
                {
                    "phase_number": 1,
                    "phase_name": "Planning & Setup",
                    "estimated_effort": "1 week",
                    "dependencies": [],
                    "tasks": [
                        {
                            "task_id": "1.1",
                            "title": "Define project requirements in detail",
                            "description": "The description provided was insufficient for detailed decomposition. Please provide more specifics.",
                            "estimated_hours": 8,
                        }
                    ],
                    "key_resources": [],
                }
            ],
        }

    return {"roadmap": roadmap}
