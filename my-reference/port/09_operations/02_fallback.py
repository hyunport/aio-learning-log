"""각 Provider 실패를 기록하면서 순서대로 대체한다."""

from collections.abc import Callable


def with_fallback(providers: list[tuple[str, Callable[[], str]]]) -> tuple[str, str]:
    errors = []
    for name, call in providers:
        try:
            return name, call()
        except Exception as error:
            errors.append(f"{name}: {error}")
    raise RuntimeError("all providers failed: " + "; ".join(errors))

