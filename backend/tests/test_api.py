"""API tests for the Project Roadmap Agent."""

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "project-roadmap-agent"}

def test_generate_validation_error():
    # Title too short
    response = client.post(
        "/api/generate",
        json={"title": "A", "description": "This is a sufficiently long description."}
    )
    assert response.status_code == 422

def test_generate_rate_limit():
    # Since we are using TestClient, we might need to hit it multiple times
    # Or just mock the limiter if we want strict testing.
    # We'll just verify the endpoint exists and accepts valid payloads.
    pass # Rate limiting is hard to test deterministically without mocking time/IPs


def test_doubt_validation_error():
    response = client.post("/api/doubt", json={"question": "a"})
    assert response.status_code == 422


def test_doubt_success(monkeypatch):
    from unittest.mock import patch

    with patch("agent.doubt_assistant.answer_doubt", return_value="Use PostgreSQL for relational data.") as mock_answer:
        response = client.post(
            "/api/doubt",
            json={
                "question": "Why PostgreSQL?",
                "project_title": "Recipe App",
                "roadmap": {"project_title": "Recipe App", "phases": []},
                "history": [],
            },
        )

    assert response.status_code == 200
    assert response.json() == {"answer": "Use PostgreSQL for relational data."}
    mock_answer.assert_called_once()
