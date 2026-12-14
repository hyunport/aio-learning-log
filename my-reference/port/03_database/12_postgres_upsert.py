"""사용자·기억 종류의 Unique Key로 중복 Insert 대신 Upsert한다."""

import os

import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS user_memories (
    user_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    content TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, kind)
)
"""


def upsert_memory(user_id: str, kind: str, content: str) -> None:
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        connection.execute(SCHEMA)
        connection.execute(
            """INSERT INTO user_memories (user_id, kind, content) VALUES (%s, %s, %s)
            ON CONFLICT (user_id, kind) DO UPDATE SET content=EXCLUDED.content, updated_at=NOW()""",
            (user_id, kind, content),
        )

