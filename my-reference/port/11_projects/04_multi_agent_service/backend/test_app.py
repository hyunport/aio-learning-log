from fastapi.testclient import TestClient

from app import app, incidents

client = TestClient(app)


def setup_function() -> None:
    incidents.clear()


def test_safe_recovery_flow() -> None:
    response = client.post("/incidents", json={"service": "mcp", "symptom": "응답 지연", "error_type": "timeout"})
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "resolved"
    assert [step["agent"] for step in body["steps"]] == ["supervisor", "diagnosis", "guardrail", "executor", "validation", "reporter"]


def test_restart_requires_approval() -> None:
    blocked = client.post("/incidents", json={"service": "backend", "symptom": "중단", "error_type": "crash"}).json()
    assert blocked["status"] == "approval_required"

    approved = client.post("/incidents", json={"service": "backend", "symptom": "중단", "error_type": "crash", "allow_execution": True}).json()
    assert approved["status"] == "resolved"


def test_persistent_failure_is_reported() -> None:
    response = client.post("/incidents", json={"service": "database", "symptom": "지속 장애", "error_type": "persistent", "allow_execution": True})
    assert response.json()["status"] == "failed"


def test_ready_and_history() -> None:
    assert client.get("/health/ready").json()["ready"] is True
    assert client.get("/incidents").json() == []

