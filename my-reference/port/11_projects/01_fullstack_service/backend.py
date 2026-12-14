"""Supabase 저장·Redis Publish·SSE를 연결한 실시간 로그 Backend."""

import asyncio
import json
import os
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Realtime Log Service")
memory_logs: list[dict] = []
memory_queue: asyncio.Queue[dict] = asyncio.Queue()


class LogCreate(BaseModel):
    service: str = Field(min_length=1)
    level: str = Field(pattern="^(INFO|WARNING|ERROR)$")
    message: str = Field(min_length=1, max_length=1000)


def save_supabase(event: dict) -> None:
    if not os.getenv("SUPABASE_URL") or not os.getenv("SUPABASE_KEY"):
        return
    from supabase import create_client

    create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"]).table("service_logs").insert(event).execute()


def publish_redis(event: dict) -> bool:
    if not os.getenv("REDIS_URL"):
        return False
    from redis import Redis

    Redis.from_url(os.environ["REDIS_URL"]).publish("service-logs", json.dumps(event, ensure_ascii=False))
    return True


@app.post("/logs", status_code=201)
async def create_log(payload: LogCreate) -> dict:
    event = {**payload.model_dump(), "created_at": datetime.now(timezone.utc).isoformat()}
    memory_logs.append(event)
    await asyncio.to_thread(save_supabase, event)
    if not await asyncio.to_thread(publish_redis, event):
        await memory_queue.put(event)
    return event


@app.get("/logs")
def list_logs(limit: int = 100) -> list[dict]:
    return memory_logs[-limit:]


async def memory_event_stream():
    while True:
        try:
            event = await asyncio.wait_for(memory_queue.get(), timeout=15)
            yield f"event: log\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
        except TimeoutError:
            yield "event: ping\ndata: {}\n\n"


async def redis_event_stream():
    from redis.asyncio import Redis

    client = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    pubsub = client.pubsub()
    await pubsub.subscribe("service-logs")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                yield f"event: log\ndata: {message['data']}\n\n"
    finally:
        await pubsub.unsubscribe("service-logs")
        await pubsub.close()
        await client.aclose()


@app.get("/stream/logs")
def stream_logs() -> StreamingResponse:
    stream = redis_event_stream() if os.getenv("REDIS_URL") else memory_event_stream()
    return StreamingResponse(stream, media_type="text/event-stream")
