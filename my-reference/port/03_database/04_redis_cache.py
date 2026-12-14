"""같은 질문의 결과를 TTL 동안 재사용한다."""

import hashlib
import os

from redis import Redis


def cache_key(question: str) -> str:
    digest = hashlib.sha256(question.strip().lower().encode()).hexdigest()
    return f"answer:{digest}"


redis_client = Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)


def save_answer(question: str, answer: str, ttl_seconds: int = 300) -> None:
    redis_client.setex(cache_key(question), ttl_seconds, answer)


def get_answer(question: str) -> str | None:
    return redis_client.get(cache_key(question))

