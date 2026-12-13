"""실행 기록(감사 로그)을 runs/run-YYYYMMDD-HHMMSS.json으로 저장한다."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .models import CrewRunResult
from .redact import redact


def run_record(result: CrewRunResult, model: str | None = None, max_revisions: int | None = None) -> dict:
    """저장할 기록 사전. 결과에 있는 것만 담으므로 API 키 같은 설정값은 들어가지 않는다."""
    return {
        "timestamp": result.started_at,
        "question": result.question,
        "ok": result.ok,
        "halted": result.halted,
        "final_status": result.final_status,
        "model": model,
        "max_revisions": max_revisions,
        "roles": [s.role for s in result.steps],
        "steps": [asdict(s) for s in result.steps],
    }


def save_run_log(result: CrewRunResult, runs_dir: str | Path, model: str | None = None, max_revisions: int | None = None) -> Path:
    """기록 파일을 쓰고 경로를 돌려준다. 같은 초에 겹치면 -2, -3 …을 붙인다."""
    runs_dir = Path(runs_dir)
    runs_dir.mkdir(parents=True, exist_ok=True)
    text = redact(json.dumps(run_record(result, model, max_revisions), ensure_ascii=False, indent=2)) + "\n"
    try:
        stamp = datetime.fromisoformat(result.started_at).strftime("%Y%m%d-%H%M%S")
    except ValueError:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    n = 1
    while True:
        path = runs_dir / (f"run-{stamp}.json" if n == 1 else f"run-{stamp}-{n}.json")
        try:
            with path.open("x", encoding="utf-8") as f:  # 덮어쓰지 않는다
                f.write(text)
            return path
        except FileExistsError:
            n += 1
