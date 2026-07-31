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

@patch("agent.nodes.clarify.ChatGoogleGenerativeAI")
def test_clarify_needs_clarification(mock_chat):
    mock_instance = MagicMock()
    mock_instance.invoke.return_value = MagicMock(
        content='{"needs_clarification": true, "question": "What platform?"}'
    )
    mock_chat.return_value = mock_instance

    result = clarify({"project_title": "App", "project_description": "Build an app."})
    assert result["needs_clarification"] is True
    assert result["clarification_question"] == "What platform?"

@patch("agent.nodes.classify.ChatGoogleGenerativeAI")
def test_classify_project(mock_chat):
    mock_instance = MagicMock()
    mock_instance.invoke.return_value = MagicMock(
        content=json.dumps({
            "project_type": "web_app",
            "project_metadata": {"skill_level": "intermediate"}
        })
    )
    mock_chat.return_value = mock_instance

    result = classify_project({"project_title": "App", "project_description": "A web app."})
    assert result["project_type"] == "web_app"
    assert result["project_metadata"]["skill_level"] == "intermediate"
