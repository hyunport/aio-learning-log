"""Supervisor가 요청을 작업으로 분해하고 의존 관계를 명시한다."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    id: str
    agent: str
    instruction: str
    depends_on: tuple[str, ...] = ()


def plan(request: str) -> list[Task]:
    tasks = []
    if "여행" in request or "날씨" in request:
        tasks.append(Task("weather-1", "weather", "목적지 날씨 조회"))
    if "여행" in request or "호텔" in request:
        tasks.append(Task("hotel-1", "hotel", "예산 내 호텔 조회"))
    dependencies = tuple(task.id for task in tasks)
    tasks.append(Task("writer-1", "writer", "결과를 일정으로 통합", dependencies))
    return tasks


def ready_tasks(tasks: list[Task], completed: set[str]) -> list[Task]:
    return [task for task in tasks if task.id not in completed and set(task.depends_on) <= completed]

