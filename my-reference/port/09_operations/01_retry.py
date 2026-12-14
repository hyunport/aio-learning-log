"""일시적 오류에만 지수 Backoff를 적용한다."""

import time
from collections.abc import Callable


class TemporaryError(RuntimeError):
    pass


def retry(operation: Callable[[], str], attempts: int = 3, base_delay: float = 0.2) -> str:
    for attempt in range(attempts):
        try:
            return operation()
        except TemporaryError:
            if attempt == attempts - 1:
                raise
            time.sleep(base_delay * (2**attempt))
    raise RuntimeError("unreachable")

