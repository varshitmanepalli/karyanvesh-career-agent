"""Interview router tests — exercise the HTTP surface with FastAPI's TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import (
    ANALYSES_COLLECTION,
    INTERVIEWS_COLLECTION,
    InMemoryDatabase,
    db,
)
from app.main import app


@pytest.fixture(autouse=True)
def _fresh_in_memory_db():
    db.db = None
    db.client = None
    db.in_memory = InMemoryDatabase()
    db.connected = False
    yield
    db.in_memory = None


@pytest.fixture
def client():
    return TestClient(app)


def test_create_interview_no_analysis_returns_404(client):
    response = client.post(
        "/api/interview/create",
        json={"analysis_session_id": "missing-session", "job_index": 0},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Analysis session not found"


def test_create_interview_without_top_matches_returns_400(client):
    # Seed an analysis with empty top_matches.
    db.in_memory[ANALYSES_COLLECTION]._docs.append(
        {
            "session_id": "no-matches",
            "ats_result": {"top_matches": []},
        }
    )
    response = client.post(
        "/api/interview/create",
        json={"analysis_session_id": "no-matches", "job_index": 0},
    )
    assert response.status_code == 400


def test_get_interview_not_found(client):
    response = client.get("/api/interview/unknown-session")
    assert response.status_code == 404


def test_webhook_ignored_without_session_id(client):
    response = client.post(
        "/api/interview/webhook",
        json={"message": {"type": "call-started", "call": {}}},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"


def test_webhook_call_started_updates_status(client):
    db.in_memory[INTERVIEWS_COLLECTION]._docs.append(
        {"session_id": "iv-1", "status": "created", "messages": []}
    )
    payload = {
        "message": {
            "type": "call-started",
            "call": {
                "id": "vapi-call-1",
                "metadata": {"interview_session_id": "iv-1"},
            },
        }
    }
    response = client.post("/api/interview/webhook", json=payload)
    assert response.status_code == 200
    doc = db.in_memory[INTERVIEWS_COLLECTION]._docs[0]
    assert doc["status"] == "in_progress"
    assert doc["vapi_call_id"] == "vapi-call-1"


def test_webhook_transcript_appends_message(client):
    db.in_memory[INTERVIEWS_COLLECTION]._docs.append(
        {"session_id": "iv-2", "status": "in_progress", "messages": []}
    )
    payload = {
        "message": {
            "type": "transcript",
            "role": "user",
            "transcript": "I have built scalable systems.",
            "call": {"metadata": {"interview_session_id": "iv-2"}},
        }
    }
    response = client.post("/api/interview/webhook", json=payload)
    assert response.status_code == 200
    doc = db.in_memory[INTERVIEWS_COLLECTION]._docs[0]
    assert len(doc["messages"]) == 1
    assert doc["messages"][0]["role"] == "user"
    assert "scalable" in doc["messages"][0]["content"]


def test_complete_interview_not_found(client):
    response = client.post(
        "/api/interview/missing/complete", json={"messages": []}
    )
    assert response.status_code == 404


def test_complete_interview_scores_text_answers(client):
    db.in_memory[INTERVIEWS_COLLECTION]._docs.append(
        {
            "session_id": "iv-text",
            "status": "created",
            "messages": [],
            "questions": [
                {
                    "question_id": "q1",
                    "question": "Tell me about ownership.",
                    "category": "behavioral",
                    "expected_keywords": ["impact", "team", "outcome"],
                }
            ],
        }
    )
    body = {
        "messages": [
            {"role": "assistant", "content": "ask"},
            {
                "role": "user",
                "content": "I had a real impact on my team and a great outcome.",
            },
        ]
    }
    response = client.post("/api/interview/iv-text/complete", json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["overall_score"] >= 80
    assert len(data["evaluations"]) == 1
    doc = db.in_memory[INTERVIEWS_COLLECTION]._docs[0]
    assert doc["status"] == "completed"
