"""단계 결과를 사람이 보는 글자로 바꾼다. --plain 출력과 TUI 탭 제목이 같은 모양을 쓴다."""

from __future__ import annotations

from .models import StepResult


def format_step_title(step: StepResult) -> str:
    """`<역할> ✔/✘ <초>s` 와, 검토 단계면 ` [PASS|FIX|UNKNOWN]`. 예: `writer ✔ 1.2s`, `reviewer ✘ 0.8s [FIX]`."""
    mark = "✔" if step.ok else "✘"
    verdict = f" [{step.decision}]" if step.decision else ""
    return f"{step.role} {mark} {step.elapsed_sec:.1f}s{verdict}"
