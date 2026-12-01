"""Unit tests for LangGraph nodes."""

import pytest
from unittest.mock import patch, MagicMock
import json

from agent.nodes.parse import parse_input
from agent.nodes.clarify import clarify
from agent.nodes.classify import classify_project
from agent.graph import route_clarify, route_self_check

# --- Parse Node ---

def test_parse_input_valid():
    state = {"project_title": "  My App  ", "project_description": "  A very good app.  "}
    result = parse_input(state)
    assert result["project_title"] == "My App"
    assert result["project_description"] == "A very good app."
    assert result["needs_clarification"] is False
    assert result["revision_count"] == 0

def test_parse_input_invalid():
    state = {"project_title": "A", "project_description": "Too short"}
    with pytest.raises(ValueError, match="Project title must be at least 3 characters"):
        parse_input(state)

# --- Router Functions ---

def test_route_clarify():
    assert route_clarify({"needs_clarification": True}) == "needs_clarification"
    assert route_clarify({"needs_clarification": False}) == "ready"

def test_route_self_check():
    assert route_self_check({"revision_needed": True, "revision_count": 0}) == "revise"
    assert route_self_check({"revision_needed": True, "revision_count": 2}) == "approved"
    assert route_self_check({"revision_needed": False, "revision_count": 0}) == "approved"

# --- LLM Nodes (Mocked) ---

@patch("agent.nodes.clarify.invoke_with_fallback")
def test_clarify_needs_clarification(mock_invoke):
    mock_invoke.return_value = MagicMock(
        content=json.dumps({
            "needs_clarification": True,
            "questions": [
                {
                    "question": "What platform?",
                    "options": ["Web", "Mobile", "Desktop", "Not sure, you decide"]
                }
            ]
        })
    )

    result = clarify({"project_title": "App", "project_description": "Build an app."})
    assert result["needs_clarification"] is True
    assert len(result["clarification_questions"]) == 1
    assert result["clarification_questions"][0]["question"] == "What platform?"
    assert len(result["clarification_questions"][0]["options"]) == 4

@patch("agent.nodes.clarify.invoke_with_fallback")
def test_clarify_no_clarification_needed(mock_invoke):
    mock_invoke.return_value = MagicMock(
        content=json.dumps({"needs_clarification": False, "questions": []})
    )

    result = clarify({
        "project_title": "E-commerce Platform",
        "project_description": "A full-stack e-commerce web app using React and Node.js with PostgreSQL, deployed on AWS for small businesses."
    })
    assert result["needs_clarification"] is False
    assert result["clarification_questions"] == []

@patch("agent.nodes.clarify.invoke_with_fallback")
def test_clarify_skip(mock_invoke):
    """When skip_clarify is True, the node should skip the LLM call entirely."""
    result = clarify({
        "project_title": "App",
        "project_description": "Build an app.",
        "skip_clarify": True,
    })
    assert result["needs_clarification"] is False
    assert result["clarification_questions"] == []
    mock_invoke.assert_not_called()

@patch("agent.nodes.classify.invoke_with_fallback")
def test_classify_project(mock_invoke):
    mock_invoke.return_value = MagicMock(
        content=json.dumps({
            "project_type": "web_app",
            "project_metadata": {"skill_level": "intermediate"}
        })
    )

    result = classify_project({"project_title": "App", "project_description": "A web app."})
    assert result["project_type"] == "web_app"
    assert result["project_metadata"]["skill_level"] == "intermediate"


# --- Fallback Logic ---

@patch("agent.llm.get_fallback_llm")
@patch("agent.llm.get_llm")
def test_invoke_with_fallback_primary_succeeds(mock_get_llm, mock_get_fallback):
    """When the primary model succeeds, fallback should not be called."""
    from agent.llm import invoke_with_fallback

    mock_primary = MagicMock()
    mock_primary.invoke.return_value = MagicMock(content="success")
    mock_get_llm.return_value = mock_primary

    result = invoke_with_fallback(["test message"], max_tokens=512)
    assert result.content == "success"
    mock_get_fallback.assert_not_called()

@patch("agent.llm.get_fallback_llm")
@patch("agent.llm.get_llm")
def test_invoke_with_fallback_primary_fails(mock_get_llm, mock_get_fallback):
    """When the primary model fails, it should retry with the fallback."""
    from agent.llm import invoke_with_fallback

    mock_primary = MagicMock()
    mock_primary.invoke.side_effect = Exception("Model unavailable")
    mock_get_llm.return_value = mock_primary

    mock_fallback = MagicMock()
    mock_fallback.invoke.return_value = MagicMock(content="fallback success")
    mock_get_fallback.return_value = mock_fallback

    result = invoke_with_fallback(["test message"], max_tokens=512)
    assert result.content == "fallback success"
    mock_get_fallback.assert_called_once()

@patch("agent.llm.get_fallback_llm")
@patch("agent.llm.get_llm")
def test_invoke_with_fallback_both_fail(mock_get_llm, mock_get_fallback):
    """When both models fail, the exception from the fallback should propagate."""
    from agent.llm import invoke_with_fallback

    mock_primary = MagicMock()
    mock_primary.invoke.side_effect = Exception("Primary unavailable")
    mock_get_llm.return_value = mock_primary

    mock_fallback = MagicMock()
    mock_fallback.invoke.side_effect = Exception("Fallback also unavailable")
    mock_get_fallback.return_value = mock_fallback

    with pytest.raises(Exception, match="Fallback also unavailable"):
        invoke_with_fallback(["test message"], max_tokens=512)


# --- Doubt Assistant ---

@patch("agent.doubt_assistant.invoke_with_fallback")
def test_answer_doubt_uses_context_and_history(mock_invoke, monkeypatch):
    from agent.doubt_assistant import answer_doubt

    monkeypatch.setenv("DOUBT_ASSISTANT_API_KEY", "gsk_test_dummy_key")
    mock_invoke.return_value = MagicMock(content="Start with Phase 1 task 1.1.")

    answer = answer_doubt(
        question="How should I start Phase 1?",
        project_title="Recipe App",
        project_description="Share recipes online.",
        roadmap={"project_title": "Recipe App", "phases": [{"phase_number": 1, "phase_name": "Setup"}]},
        history=[
            {"role": "user", "content": "What stack is used?"},
            {"role": "assistant", "content": "FastAPI and React."},
        ],
    )

    assert answer == "Start with Phase 1 task 1.1."
    mock_invoke.assert_called_once()
    call_args, call_kwargs = mock_invoke.call_args
    messages = call_args[0]
    assert "Recipe App" in messages[0].content
    assert "Phase 1" in messages[-1].content
    assert call_kwargs["api_key_env"] == "DOUBT_ASSISTANT_API_KEY"


def test_answer_doubt_missing_key(monkeypatch):
    from agent.doubt_assistant import answer_doubt

    monkeypatch.delenv("DOUBT_ASSISTANT_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="not configured"):
        answer_doubt(question="How do I deploy this?")


def test_answer_doubt_empty_question(monkeypatch):
    from agent.doubt_assistant import answer_doubt

    monkeypatch.setenv("DOUBT_ASSISTANT_API_KEY", "gsk_test_dummy_key")

    with pytest.raises(ValueError, match="at least 2 characters"):
        answer_doubt(question=" ")
