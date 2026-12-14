"""Evaluator가 명확한 기준으로 결과를 검사하고 Reviser가 제한적으로 수정한다."""

from collections.abc import Callable


def evaluate(text: str) -> list[str]:
    issues = []
    if "근거:" not in text:
        issues.append("근거가 없습니다.")
    if len(text) < 20:
        issues.append("설명이 너무 짧습니다.")
    return issues


def revise_until_passed(draft: str, reviser: Callable[[str, list[str]], str], max_revisions: int = 2) -> str:
    current = draft
    for _ in range(max_revisions + 1):
        issues = evaluate(current)
        if not issues:
            return current
        current = reviser(current, issues)
    raise RuntimeError("수정 후에도 평가 기준을 통과하지 못했습니다.")

