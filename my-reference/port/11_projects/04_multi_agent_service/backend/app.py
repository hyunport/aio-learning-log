"""진단→복구→검증→보고 Agent가 협업하는 Auto-Healing API."""

import asyncio
import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field

app = FastAPI(title="Auto-Healing Multi-agent Service")
incidents: dict[str, dict] = {}


class IncidentCreate(BaseModel):
    service: str = Field(min_length=1)
    symptom: str = Field(min_length=1)
    error_type: str = Field(pattern="^(timeout|connection|provider|crash|persistent|unknown)$")
    allow_execution: bool = False


def diagnose(error_type: str) -> dict:
    strategies = {
        "timeout": "retry",
        "connection": "reconnect",
        "provider": "fallback",
        "crash": "restart",
        "persistent": "restart",
        "unknown": "manual_review",
    }
    return {"agent": "diagnosis", "error_type": error_type, "strategy": strategies[error_type]}


def guard(strategy: str, allow_execution: bool) -> dict:
    automatic = {"retry", "reconnect", "fallback"}
    allowed = strategy in automatic or allow_execution
    return {"agent": "guardrail", "allowed": allowed, "reason": "automatic_safe" if strategy in automatic else "approval_required"}


def execute(strategy: str, allowed: bool) -> dict:
    if not allowed:
        return {"agent": "executor", "status": "blocked", "strategy": strategy}
    return {"agent": "executor", "status": "simulated", "strategy": strategy}


def validate(error_type: str, execution: dict) -> dict:
    recovered = execution["status"] == "simulated" and error_type != "persistent"
    return {"agent": "validation", "health": "ready" if recovered else "unhealthy", "recovered": recovered}


def persist_incident(incident: dict) -> None:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        import psycopg

        with psycopg.connect(database_url) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, service TEXT, status TEXT, payload JSONB, created_at TIMESTAMPTZ)"
            )
            connection.execute(
                "INSERT INTO incidents VALUES (%s, %s, %s, %s::jsonb, %s) ON CONFLICT (id) DO UPDATE SET status=EXCLUDED.status, payload=EXCLUDED.payload",
                (incident["id"], incident["service"], incident["status"], json.dumps(incident, ensure_ascii=False), incident["created_at"]),
            )
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        from redis import Redis

        Redis.from_url(redis_url).publish("incidents", json.dumps(incident, ensure_ascii=False))


async def auto_heal(payload: IncidentCreate) -> dict:
    diagnosis = diagnose(payload.error_type)
    guarded = guard(diagnosis["strategy"], payload.allow_execution)
    execution = execute(diagnosis["strategy"], guarded["allowed"])
    validation = validate(payload.error_type, execution)
    if execution["status"] == "blocked":
        incident_status = "approval_required"
    else:
        incident_status = "resolved" if validation["recovered"] else "failed"
    return {
        "id": str(uuid.uuid4()),
        "service": payload.service,
        "symptom": payload.symptom,
        "status": incident_status,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "steps": [
            {"agent": "supervisor", "status": "accepted"},
            diagnosis,
            guarded,
            execution,
            validation,
            {"agent": "reporter", "summary": f"복구 상태: {incident_status}"},
        ],
    }


@app.post("/incidents", status_code=201)
async def create_incident(payload: IncidentCreate) -> dict:
    incident = await auto_heal(payload)
    incidents[incident["id"]] = incident
    await asyncio.to_thread(persist_incident, incident)
    return incident


@app.get("/incidents")
def list_incidents() -> list[dict]:
    return list(incidents.values())


@app.get("/incidents/{incident_id}")
def read_incident(incident_id: str) -> dict:
    if incident_id not in incidents:
        raise HTTPException(status_code=404, detail="incident not found")
    return incidents[incident_id]


@app.get("/health/live")
def live() -> dict:
    return {"status": "alive"}


@app.get("/health/ready")
def ready(response: Response) -> dict:
    dependencies = {"workflow": "ok"}
    ready_state = all(value == "ok" for value in dependencies.values())
    if not ready_state:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"ready": ready_state, "dependencies": dependencies}

