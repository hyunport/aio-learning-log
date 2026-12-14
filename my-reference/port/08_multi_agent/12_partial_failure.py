"""병렬 Agent 중 일부가 실패해도 성공 결과와 실패 정보를 모두 보존한다."""

import asyncio
from collections.abc import Awaitable


async def collect_partial(names: list[str], jobs: list[Awaitable]) -> dict:
    results = await asyncio.gather(*jobs, return_exceptions=True)
    succeeded, failed = {}, {}
    for name, result in zip(names, results, strict=True):
        if isinstance(result, Exception):
            failed[name] = {"error": type(result).__name__, "message": str(result)}
        else:
            succeeded[name] = result
    return {"succeeded": succeeded, "failed": failed, "partial": bool(succeeded and failed)}

