"""pgvector에 Chunk와 Embedding을 저장하고 Cosine Distance로 검색한다."""

import os

import psycopg

SCHEMA_SQL = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS rag_chunks (
    id BIGSERIAL PRIMARY KEY,
    source TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(768) NOT NULL
);
"""


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(str(value) for value in values) + "]"


def save_chunks(source: str, chunks: list[str], embeddings: list[list[float]]) -> None:
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        connection.execute(SCHEMA_SQL)
        connection.executemany(
            "INSERT INTO rag_chunks (source, content, embedding) VALUES (%s, %s, %s::vector)",
            [(source, chunk, vector_literal(embedding)) for chunk, embedding in zip(chunks, embeddings, strict=True)],
        )


def search_chunks(query_embedding: list[float], limit: int = 3) -> list[tuple[str, float]]:
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        rows = connection.execute(
            "SELECT content, 1 - (embedding <=> %s::vector) AS score FROM rag_chunks ORDER BY embedding <=> %s::vector LIMIT %s",
            (vector_literal(query_embedding), vector_literal(query_embedding), limit),
        ).fetchall()
    return [(content, float(score)) for content, score in rows]

