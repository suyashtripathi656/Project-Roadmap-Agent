"""Clarify node — decides if the description is detailed enough to plan from."""

from __future__ import annotations

import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import invoke_with_fallback
from agent.state import RoadmapState

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are an expert software project analyst. Your job is to decide whether a
project description contains enough information to create a useful development
roadmap.

Specifically, check whether the description addresses:
1. What the project does (core functionality)
2. Rough scope or scale (small script vs. production system)
3. Any technical constraints or preferences (language, framework, platform)
4. Target users or deployment context

If the description is clear enough on at least points 1 and 2, respond with:
{"needs_clarification": false, "questions": []}

If key information is missing and would significantly change the roadmap,
generate up to 8 clarifying questions. Each question must include an array of 
3-4 mutually exclusive, genuinely useful answer options based on the project type. 
The LAST option for EVERY question MUST be a catch-all fallback like "Not sure, you decide".

Respond with:
{
  "needs_clarification": true, 
  "questions": [
    {
      "question": "Your question here?",
      "options": ["Option 1", "Option 2", "Option 3", "Not sure, you decide"]
    }
  ]
}

Respond ONLY with valid JSON. No markdown, no explanation.
"""


def clarify(state: RoadmapState) -> dict:
    """Evaluate whether the description is specific enough to plan from.

    If not, returns a list of clarifying questions with options.
    """
    if state.get("skip_clarify"):
        return {
            "needs_clarification": False,
            "clarification_questions": [],
        }

    # Increase max_tokens as we are asking for multiple questions with options
    llm_kwargs = {"max_tokens": 1024, "temperature": 0}

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Project title: {state['project_title']}\n\n"
                f"Project description: {state['project_description']}"
            )
        ),
    ]

    try:
        response = invoke_with_fallback(messages, **llm_kwargs)
        text = response.content.strip()

        # Remove markdown code blocks if the LLM still returns them despite instructions
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        result = json.loads(text)
    except Exception as e:
        logger.warning(f"Failed to parse clarification JSON: {e}")
        # If the model didn't return valid JSON, assume it's clear enough
        return {
            "needs_clarification": False,
            "clarification_questions": [],
        }

    return {
        "needs_clarification": bool(result.get("needs_clarification", False)),
        "clarification_questions": result.get("questions", []),
    }
