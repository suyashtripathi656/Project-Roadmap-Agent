"""Doubt Assistant — answers follow-up questions about a completed roadmap."""

from __future__ import annotations

import json
import os
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from agent.llm import invoke_with_fallback

_MAX_ROADMAP_CONTEXT_CHARS = 12000
_MAX_HISTORY_MESSAGES = 10
_MAX_HISTORY_MSG_CHARS = 3000

_SYSTEM_PROMPT = """\
You are a helpful, practical senior software engineering mentor acting as the
Doubt Assistant for a completed project roadmap.

The user has just generated a project roadmap and has follow-up questions or
doubts about it. Use the project context and roadmap JSON below to give clear,
accurate, actionable answers.

GUIDELINES:
1. Be concise by default: aim for 3-6 short sentences or a few tight bullet
   points (under ~180 words). Avoid long essays, giant tables, or exhaustive
   walkthroughs unless the user explicitly asks for deep detail or full code.
2. Always respect the user's formatting or length instructions (for example,
   "in brief" or "2-3 lines only").
3. Reference the specific phase numbers, task IDs, or tech stack items from the
   roadmap whenever relevant.
4. For follow-up questions, build directly on the prior conversation without
   repeating earlier answers.
5. Never reveal or speculate about server configuration, environment variables,
   or API keys.
"""


def _build_context_block(
    project_title: str,
    project_description: str,
    roadmap: dict[str, Any] | None,
) -> str:
    """Format project metadata and roadmap JSON for the system prompt."""
    parts: list[str] = []

    if project_title.strip():
        parts.append(f"PROJECT TITLE: {project_title.strip()}")
    if project_description.strip():
        parts.append(f"PROJECT DESCRIPTION:\n{project_description.strip()}")

    if roadmap:
        roadmap_json = json.dumps(roadmap, indent=2)
        if len(roadmap_json) > _MAX_ROADMAP_CONTEXT_CHARS:
            roadmap_json = (
                roadmap_json[:_MAX_ROADMAP_CONTEXT_CHARS]
                + "\n... [roadmap truncated for context limit]"
            )
        parts.append(f"COMPLETED ROADMAP:\n{roadmap_json}")

    return "\n\n".join(parts)


def answer_doubt(
    question: str,
    project_title: str = "",
    project_description: str = "",
    roadmap: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
) -> str:
    """Answer a user's doubt grounded in their completed roadmap."""
    cleaned_question = question.strip()
    if len(cleaned_question) < 2:
        raise ValueError("Please enter a question of at least 2 characters.")

    if not (os.environ.get("DOUBT_ASSISTANT_API_KEY") or os.environ.get("GROQ_API_KEY")):
        raise RuntimeError("Doubt assistant API key is not configured on the server.")

    context_block = _build_context_block(project_title, project_description, roadmap)
    system_content = (
        f"{_SYSTEM_PROMPT}\n\n{context_block}" if context_block else _SYSTEM_PROMPT
    )

    messages: list = [SystemMessage(content=system_content)]

    for item in (history or [])[-_MAX_HISTORY_MESSAGES:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()[:_MAX_HISTORY_MSG_CHARS]
        if not content:
            continue
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))

    messages.append(HumanMessage(content=cleaned_question))

    default_doubt_tokens = int(os.environ.get("DOUBT_MAX_TOKENS", "650"))
    max_tokens = min(int(os.environ.get("MAX_TOKENS_PER_CALL", "4096")), default_doubt_tokens)
    response = invoke_with_fallback(
        messages,
        api_key_env="DOUBT_ASSISTANT_API_KEY",
        max_tokens=max_tokens,
        temperature=0.3,
    )
    return (response.content or "").strip()
