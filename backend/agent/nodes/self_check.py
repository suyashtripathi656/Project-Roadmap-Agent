"""Self-check node — reviews the draft roadmap for gaps and issues."""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import invoke_with_fallback
from agent.state import RoadmapState

_SYSTEM_PROMPT = """\
You are a senior engineering manager reviewing a project roadmap for
completeness and realism. Evaluate the roadmap against this checklist:

1. COMPLETENESS — Are these standard phases present?
   - Project setup / environment configuration
   - Core feature implementation (at least 1 phase)
   - Testing (unit, integration, or e2e)
   - Documentation
   - CI/CD or deployment
   - Security considerations (if applicable to project type)

2. REALISM — Given the stated skill level and timeline:
   - Are effort estimates plausible? (not 2 hours for a full auth system)
   - Is the total scope achievable in the estimated timeline?
   - Are individual task descriptions specific enough to act on?

3. DEPENDENCIES — Are phase dependencies correct?
   - No circular dependencies
   - No phase depending on a later phase
   - Core implementation before testing/deployment

4. QUALITY — Are tasks too vague or too granular?
   - Each task should be a concrete deliverable, not "do the thing"
   - Tasks shouldn't be so small they're trivial (< 1 hour each)

RESPONSE FORMAT — respond with ONLY valid JSON:
{
  "revision_needed": true/false,
  "feedback": "Specific, actionable feedback listing what to fix. Empty string if no revision needed."
}

Be strict but fair. Only flag revision_needed=true if there are genuine
gaps that would make the roadmap misleading. Minor style issues are fine.
"""


def self_check(state: RoadmapState) -> dict:
    """Review the draft roadmap for gaps, unrealistic estimates, and issues.

    If problems are found and we haven't hit the revision cap,
    sets revision_needed=True with specific feedback for the decompose node.
    """
    llm_kwargs = {"max_tokens": 1024, "temperature": 0}

    roadmap = state.get("roadmap", {})
    metadata = state.get("project_metadata", {})

    context = (
        f"PROJECT TYPE: {state.get('project_type', 'other')}\n"
        f"SKILL LEVEL: {metadata.get('skill_level', 'intermediate')}\n"
        f"ESTIMATED TIMELINE: {metadata.get('estimated_timeline', 'flexible')}\n\n"
        f"ROADMAP TO REVIEW:\n{json.dumps(roadmap, indent=2)}"
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=context),
    ]

    response = invoke_with_fallback(messages, **llm_kwargs)
    text = response.content.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        # If parsing fails, assume it's fine — don't loop forever
        return {
            "revision_needed": False,
            "revision_feedback": "",
            "revision_count": state.get("revision_count", 0) + 1,
        }

    return {
        "revision_needed": bool(result.get("revision_needed", False)),
        "revision_feedback": result.get("feedback", ""),
        "revision_count": state.get("revision_count", 0) + 1,
    }
