"""데이터 의존성이 있으면 순차, 서로 독립적이면 병렬 실행한다."""

import asyncio
from collections.abc import Awaitable, Callable

Worker = Callable[[dict], Awaitable[dict]]


async def sequential(initial: dict, workers: list[Worker]) -> dict:
    state = initial
    for worker in workers:
        state = await worker(state)
    return state


async def parallel(initial: dict, workers: list[Worker]) -> list[dict]:
    return await asyncio.gather(*(worker(initial.copy()) for worker in workers))

