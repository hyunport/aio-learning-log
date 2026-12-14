"""한 실행의 단계별 상태를 PostgreSQL에 Append-only Event로 남긴다."""

import json
import os

import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS execution_events (
    id BIGSERIAL PRIMARY KEY,
    trace_id TEXT NOT NULL,
    step TEXT NOT NULL,
    status TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_execution_events_trace ON execution_events(trace_id, created_at);
"""


def append_event(trace_id: str, step: str, status: str, payload: dict) -> None:
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        connection.execute(SCHEMA)
        connection.execute(
            "INSERT INTO execution_events (trace_id, step, status, payload) VALUES (%s, %s, %s, %s::jsonb)",
            (trace_id, step, status, json.dumps(payload, ensure_ascii=False)),
        )

