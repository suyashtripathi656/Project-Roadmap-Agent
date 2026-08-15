"""Classify node — determines the project type and extracts metadata."""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import invoke_with_fallback
from agent.state import RoadmapState

_SYSTEM_PROMPT = """\
You are an expert software architect. Given a project title and description,
you must:

1. CLASSIFY the project into exactly one of these types:
   web_app, ml_pipeline, data_analysis, mobile_app, security_tool,
   devops_infra, api_service, desktop_app, cli_tool, game, other

2. EXTRACT or INFER the following metadata from the description:
   - skill_level: "beginner", "intermediate", or "advanced"
     (infer from the complexity of what they describe)
   - estimated_timeline: a human-readable estimate like "2-4 weeks"
   - tech_stack_hints: list of any technologies, languages, or frameworks
     mentioned or strongly implied
   - deployment_target: where this will likely run (e.g. "cloud", "local",
     "mobile device", "browser", "on-premise")

Respond with ONLY valid JSON in this exact format:
{
  "project_type": "web_app",
  "project_metadata": {
    "skill_level": "intermediate",
    "estimated_timeline": "3-5 weeks",
    "tech_stack_hints": ["React", "Node.js", "PostgreSQL"],
    "deployment_target": "cloud"
  }
}

No markdown, no explanation — just the JSON object.
"""


def classify_project(state: RoadmapState) -> dict:
    """Classify the project type and extract planning metadata.

    Uses the full title + description + any clarification answers
    the user may have appended to the description.
    """
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Project title: {state['project_title']}\n\n"
                f"Project description: {state['project_description']}"
            )
        ),
    ]

    response = invoke_with_fallback(messages, max_tokens=512, temperature=0)
    text = response.content.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        # Fallback: unclassifiable
        return {
            "project_type": "other",
            "project_metadata": {
                "skill_level": "intermediate",
                "estimated_timeline": "4-8 weeks",
                "tech_stack_hints": [],
                "deployment_target": "unknown",
            },
        }

    return {
        "project_type": result.get("project_type", "other"),
        "project_metadata": result.get("project_metadata", {}),
    }
