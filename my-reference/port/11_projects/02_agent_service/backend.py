"""일정 조정 Agent를 HTTP API로 제공한다."""

from fastapi import FastAPI
from pydantic import BaseModel

from workflow import run

app = FastAPI(title="Schedule Agent")


class ScheduleRequest(BaseModel):
    request: str
    participant: str = ""


@app.post("/schedule")
def schedule(payload: ScheduleRequest) -> dict:
    return run(payload.request, payload.participant)

