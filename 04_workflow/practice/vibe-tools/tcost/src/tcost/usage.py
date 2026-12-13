"""Collect and aggregate test report (runs/*.json) usage and monthly cost projections."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Sequence

from tcost import prices as prices_mod

BLOCKS = "▁▂▃▄▅▆▇█"
_TS_RE = re.compile(r"-(\d{8})-(\d{2})\d{4}")


def extract_hour(path: str | Path) -> str:
    """Extract the 2-digit hour from report filename like lab03-20261028-153000.json."""
    name = Path(path).stem
    m = _TS_RE.search(name)
    if m:
        return f"{m.group(2)}:00"
    return "unknown"


def is_report_data(data: Any) -> bool:
    """Return True if parsed JSON represents a test run report."""
    return isinstance(data, dict) and isinstance(data.get("results"), list)


def iter_report_files(paths: Sequence[str | Path]) -> list[Path]:
    """Expand files and directories into sorted report JSON paths."""
    found: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            found.append(p)
        elif p.is_dir():
            found.extend(sorted(p.glob("*.json")))
        else:
            raise FileNotFoundError(f"Path not found: {p}")
    return found


def _empty_bucket(include_requests: bool = False) -> dict[str, Any]:
    bucket: dict[str, Any] = {
        "calls": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "cost_usd": 0.0,
    }
    if include_requests:
        bucket["requests"] = 0
    return bucket


def hour_bars(by_hour: dict[str, dict[str, Any]], width: int = 8) -> dict[str, str]:
    """Build Unicode spark/bar strings (using ▁▂▃▄▅▆▇█) for hourly costs or calls."""
    if not by_hour:
        return {}
    values = {
        h: float(row.get("cost_usd") or 0.0) or float(row.get("calls") or 0)
        for h, row in by_hour.items()
    }
    max_val = max(values.values(), default=0.0)
    bars: dict[str, str] = {}
    for h, val in values.items():
        if max_val <= 0 or val <= 0:
            bars[h] = BLOCKS[0]
        else:
            ratio = min(1.0, max(0.0, val / max_val))
            idx = min(len(BLOCKS) - 1, int(round(ratio * (len(BLOCKS) - 1))))
            bars[h] = BLOCKS[idx] * max(1, int(round(ratio * width)))
    return bars


def collect_usage(
    paths: Sequence[str | Path],
    prices: dict[str, Any] | None = None,
    per_day: int | None = None,
    days: int = 22,
) -> dict[str, Any]:
    """Aggregate usage.by_step across report files and compute monthly projection."""
    if days < 0 or (per_day is not None and per_day < 0):
        raise ValueError("per_day and days must be non-negative")

    price_table = prices if prices is not None else prices_mod.load()
    known_models = (price_table.get("models") or {})

    files = iter_report_files(paths)
    report_count = 0
    requests_count = 0
    calls_count = 0
    skipped_count = 0
    total_prompt = 0
    total_completion = 0
    total_cost = 0.0

    by_model: dict[str, dict[str, Any]] = {}
    by_user: dict[str, dict[str, Any]] = {}
    by_hour: dict[str, dict[str, Any]] = {}

    for file_path in files:
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not is_report_data(data):
            continue

        report_count += 1
        hour_key = extract_hour(file_path)

        for item in data.get("results", []):
            if not isinstance(item, dict):
                skipped_count += 1
                continue
            status = item.get("status", 200)
            resp = item.get("response")
            if isinstance(status, int) and status >= 400:
                skipped_count += 1
                continue
            if not isinstance(resp, dict):
                skipped_count += 1
                continue
            usage_obj = resp.get("usage")
            by_step = usage_obj.get("by_step") if isinstance(usage_obj, dict) else None
            if not isinstance(by_step, dict) or len(by_step) == 0:
                skipped_count += 1
                continue

            requests_count += 1
            req_obj = item.get("request")
            user = (
                str(req_obj.get("user")).strip()
                if isinstance(req_obj, dict) and req_obj.get("user")
                else "unknown"
            )

            user_bucket = by_user.setdefault(user, _empty_bucket(include_requests=True))
            user_bucket["requests"] += 1

            hour_bucket = by_hour.setdefault(hour_key, _empty_bucket(include_requests=True))
            hour_bucket["requests"] += 1

            for _step_name, step_row in by_step.items():
                if not isinstance(step_row, dict):
                    continue
                model_name = str(step_row.get("model") or "unknown")
                p_tok = int(step_row.get("prompt_tokens") or 0)
                c_tok = int(step_row.get("completion_tokens") or 0)
                if step_row.get("cost_usd") is not None:
                    step_cost = float(step_row["cost_usd"])
                elif model_name in known_models:
                    step_cost = prices_mod.cost(model_name, p_tok, c_tok, price_table)
                else:
                    step_cost = 0.0

                calls_count += 1
                total_prompt += p_tok
                total_completion += c_tok
                total_cost = round(total_cost + step_cost, 8)

                m_bucket = by_model.setdefault(model_name, _empty_bucket(include_requests=False))
                m_bucket["calls"] += 1
                m_bucket["prompt_tokens"] += p_tok
                m_bucket["completion_tokens"] += c_tok
                m_bucket["cost_usd"] = round(m_bucket["cost_usd"] + step_cost, 8)

                user_bucket["calls"] += 1
                user_bucket["prompt_tokens"] += p_tok
                user_bucket["completion_tokens"] += c_tok
                user_bucket["cost_usd"] = round(user_bucket["cost_usd"] + step_cost, 8)

                hour_bucket["calls"] += 1
                hour_bucket["prompt_tokens"] += p_tok
                hour_bucket["completion_tokens"] += c_tok
                hour_bucket["cost_usd"] = round(hour_bucket["cost_usd"] + step_cost, 8)

    avg_usd = round(total_cost / requests_count, 8) if requests_count > 0 else 0.0
    effective_per_day = per_day if per_day is not None else requests_count
    projected_month_usd = (
        round((total_cost / requests_count) * effective_per_day * days, 8)
        if requests_count > 0
        else 0.0
    )

    return {
        "reports": report_count,
        "requests": requests_count,
        "calls": calls_count,
        "skipped": skipped_count,
        "prompt_tokens": total_prompt,
        "completion_tokens": total_completion,
        "cost_usd": total_cost,
        "avg_usd": avg_usd,
        "per_day": effective_per_day,
        "days": days,
        "projected_month_usd": projected_month_usd,
        "by_model": by_model,
        "by_user": by_user,
        "by_hour": dict(sorted(by_hour.items())),
        "hour_bars": hour_bars(dict(sorted(by_hour.items()))),
    }
