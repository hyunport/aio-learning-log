"""Adapters for the optional tlog and tcheck command-line tools."""

from __future__ import annotations

import json
import shutil
import subprocess


def tool_lines(
    api: str | None,
    from_date: str = "2026-10-26",
    to_date: str = "2026-10-30",
) -> list[str]:
    """Run installed companion tools and summarize each result in one line."""
    lines = [_tlog_line(api, from_date, to_date), _tcheck_line()]
    return lines


def _tlog_line(api: str | None, from_date: str, to_date: str) -> str:
    executable = shutil.which("tlog")
    if executable is None:
        return "tlog: not installed"
    if not api:
        return "tlog: not available (set --api or TOPS_API)"
    command = [
        executable,
        "slo",
        "--url",
        api,
        "--from",
        from_date,
        "--to",
        to_date,
        "--json",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "tlog: cannot read"
    if result.returncode != 0:
        return "tlog: cannot read"
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return "tlog: cannot read"
    if not isinstance(payload, dict):
        return "tlog: cannot read"
    breaches = payload.get("breaches", [])
    if isinstance(breaches, dict):
        breach_names = [str(name) for name, active in breaches.items() if active]
    elif isinstance(breaches, list):
        breach_names = [
            str(item.get("metric", item.get("name", "unknown")))
            if isinstance(item, dict)
            else str(item)
            for item in breaches
        ]
    else:
        breach_names = []
    total_runs = payload.get(
        "total_runs", payload.get("total", payload.get("runs", 0))
    )
    if isinstance(total_runs, dict):
        total_runs = total_runs.get("total", 0)
    names = ", ".join(breach_names) if breach_names else "none"
    return f"tlog: breaches {names} ({total_runs} runs)"


def _tcheck_line() -> str:
    executable = shutil.which("tcheck")
    if executable is None:
        return "tcheck: not installed"
    try:
        result = subprocess.run(
            [executable, "--help"], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return "tcheck: cannot read"
    first_line = next((line.strip() for line in result.stdout.splitlines() if line.strip()), "")
    if result.returncode != 0 or not first_line:
        return "tcheck: cannot read"
    return f"tcheck: installed ({first_line})"
