"""Redis에는 현재 대화를, PostgreSQL에는 확정된 기록을 저장한다."""

import json

from redis import Redis


class SessionMemory:
    def __init__(self, redis_client: Redis, ttl_seconds: int = 1800) -> None:
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds

    def append(self, session_id: str, role: str, content: str) -> None:
        key = f"session:{session_id}:messages"
        self.redis.rpush(key, json.dumps({"role": role, "content": content}, ensure_ascii=False))
        self.redis.expire(key, self.ttl_seconds)

    def read(self, session_id: str) -> list[dict]:
        return [json.loads(item) for item in self.redis.lrange(f"session:{session_id}:messages", 0, -1)]

# 대화 종료 시 read() 결과를 03_postgres_history.py의 저장 함수에 전달합니다.

