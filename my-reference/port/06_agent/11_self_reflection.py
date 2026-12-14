"""평가 결과에 따라 수정하되 최대 반복 횟수에서 반드시 종료한다."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Review:
    passed: bool
    reason: str
    correction: str = ""


def reflect_and_retry(produce: Callable[[str], str], review: Callable[[str], Review], request: str, max_iterations: int = 3) -> str:
    prompt = request
    for _ in range(max_iterations):
        answer = produce(prompt)
        result = review(answer)
        if result.passed:
            return answer
        prompt = f"{request}\n이전 결과: {answer}\n수정 지침: {result.correction}"
    raise RuntimeError("Self-Reflection 반복 후에도 기준을 통과하지 못했습니다.")

