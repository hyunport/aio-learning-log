"""Ollama Embedding API로 여러 문장을 Vector로 변환한다."""

import os

import httpx
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv(usecwd=True))


def embed(texts: list[str]) -> list[list[float]]:
    response = httpx.post(
        f"{os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434').rstrip('/')}/api/embed",
        json={"model": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"), "input": texts},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["embeddings"]

