"""질문과 검색 설정을 Hash로 만들어 RAG 결과를 일정 시간 재사용한다."""

import hashlib
import json
import os

from redis import Redis


def key(question: str, model: str, limit: int) -> str:
    payload = json.dumps({"question": question, "model": model, "limit": limit}, sort_keys=True)
    return "rag:" + hashlib.sha256(payload.encode()).hexdigest()


def cached_answer(question: str, model: str, limit: int = 3) -> str | None:
    client = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    return client.get(key(question, model, limit))


def save_answer(question: str, model: str, answer: str, limit: int = 3, ttl: int = 300) -> None:
    client = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    client.setex(key(question, model, limit), ttl, answer)

