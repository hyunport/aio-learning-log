"""Redacted JSON Lines execution log."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_REDACTIONS = (
    re.compile(r"(?i)(\bsk-)[A-Za-z0-9_-]+"),
    re.compile(r"(?i)(\bBearer\s+)[^\s,;]+"),
    re.compile(r"(?i)(\b(?:api_key|token|password)=)[^&\s]+"),
)


def redact(text: str) -> str:
    for pattern in _REDACTIONS:
        text = pattern.sub(lambda match: match.group(1) + "***", text)
    return text


def log_path(path: str | Path | None = None) -> Path:
    if path is not None:
        return Path(path).expanduser()
    if os.environ.get("TRETRY_LOG"):
        return Path(os.environ["TRETRY_LOG"]).expanduser()
    return Path.home() / ".tretry" / "log.jsonl"


class Logger:
    def __init__(self, path: str | Path | None = None):
        self.path = log_path(path)

    def write(self, *, run: str, kind: str, target: str, attempt: int, started: float,
              seconds: float, ok: bool, error: str = "", status: int | None = None,
              waited: float = 0, fallback: bool = False, final: bool = False,
              result: str = "") -> None:
        row = {
            "at": datetime.now(timezone.utc).isoformat(), "run": run, "kind": kind,
            "target": redact(target), "attempt": attempt, "started": started,
            "seconds": seconds, "ok": ok, "error": redact(error), "status": status,
            "waited": waited, "fallback": fallback, "final": final,
            "result": redact(result),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_log(path: str | Path | None = None) -> list[dict[str, Any]]:
    target = log_path(path)
    if not target.exists():
        return []
    rows = []
    with target.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                rows.append(json.loads(line))
            except (json.JSONDecodeError, TypeError):
                continue
    return rows


def rank_targets(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize targets by run count and failed attempts, most failures first."""
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        target = str(row.get("target", ""))
        if not target:
            continue
        item = grouped.setdefault(target, {"target": target, "runs": set(), "failed": 0})
        run = row.get("run")
        if run is not None:
            item["runs"].add(run)
        if not row.get("fallback", False) and row.get("ok") is False:
            item["failed"] += 1
    ranked = [{"target": target, "runs": len(item["runs"]), "failed": item["failed"]}
              for target, item in grouped.items()]
    return sorted(ranked, key=lambda item: (-item["failed"], item["target"].casefold()))


def stats(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate run outcomes by target, excluding fallback runs from success rate."""
    targets: dict[str, dict[str, dict[str, Any]]] = {}
    for row in rows:
        target = str(row.get("target", ""))
        run_id = row.get("run")
        if not target or run_id is None:
            continue
        run = targets.setdefault(target, {}).setdefault(run_id, {
            "attempts": 0, "failed": 0, "fallback": False, "normal_ok": False, "duration": 0.0,
        })
        if row.get("fallback"):
            run["fallback"] = True
        elif int(row.get("attempt", 0) or 0) > 0:
            run["attempts"] += 1
            if row.get("ok") is False:
                run["failed"] += 1
            if row.get("final") and row.get("result") == "ok" and row.get("ok") is True:
                run["normal_ok"] = True
        try:
            end = float(row.get("started", 0)) + float(row.get("seconds", 0))
            run["duration"] = max(run["duration"], end)
        except (TypeError, ValueError):
            pass

    result = []
    for target, runs in targets.items():
        count = len(runs)
        durations = sorted(item["duration"] for item in runs.values())
        p95_index = max(0, (95 * count + 99) // 100 - 1)
        result.append({
            "target": target,
            "runs": count,
            "ok_percent": round(sum(item["normal_ok"] for item in runs.values()) * 100 / count) if count else 0,
            "tries_per_run": round(sum(item["attempts"] for item in runs.values()) / count, 2) if count else 0.0,
            "failed": sum(item["failed"] for item in runs.values()),
            "fallbacks": sum(item["fallback"] for item in runs.values()),
            "p95_seconds": round(durations[p95_index], 2) if durations else 0.0,
        })
    return sorted(result, key=lambda item: (-item["failed"], item["target"].casefold()))


def breaker_open(rows: list[dict[str, Any]], target: str, threshold: int = 5, *,
                 now: datetime | None = None, window: float = 60) -> bool:
    if threshold <= 0:
        return False
    now = now or datetime.now(timezone.utc)
    cutoff = now.timestamp() - window
    recent = []
    for row in rows:
        if row.get("target") != target or row.get("fallback") or int(row.get("attempt", 0) or 0) <= 0:
            continue
        try:
            stamp = datetime.fromisoformat(str(row["at"]))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            timestamp = stamp.timestamp()
        except (KeyError, TypeError, ValueError):
            continue
        if cutoff <= timestamp <= now.timestamp():
            recent.append((timestamp, row))
    recent.sort(key=lambda item: item[0])
    tail = [row for _, row in recent[-threshold:]]
    return len(tail) == threshold and all(row.get("ok") is False for row in tail)
