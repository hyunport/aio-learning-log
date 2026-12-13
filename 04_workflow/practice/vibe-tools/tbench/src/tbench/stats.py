from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

ERROR_KINDS = ("connect", "timeout", "http_5xx", "http_4xx")
SPARK_BLOCKS = "▁▂▃▄▅▆▇█"
TIMING_ORDER = ("classify_ms", "faq_ms", "ticket_ms", "data_ms", "answer_ms", "review_ms", "total_ms")


@dataclass(slots=True)
class CallRecord:
    i: int
    status: int
    seconds: float
    error_kind: str | None = None
    note: str = ""
    timings: dict[str, float] | None = None
    timestamp: str = ""

    @property
    def ok(self) -> bool:
        return self.error_kind is None and 200 <= self.status < 400

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "i": self.i,
            "status": self.status,
            "seconds": round(self.seconds, 4),
            "error_kind": self.error_kind,
            "note": self.note,
            "timestamp": self.timestamp,
        }
        if self.timings:
            data["timings"] = dict(self.timings)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CallRecord:
        raw_timings = data.get("timings")
        timings: dict[str, float] | None = None
        if isinstance(raw_timings, dict):
            timings = {
                str(k): float(v)
                for k, v in raw_timings.items()
                if isinstance(v, (int, float))
            }
        return cls(
            i=int(data.get("i", data.get("run", 0))),
            status=int(data.get("status", 0)),
            seconds=float(data.get("seconds", 0.0)),
            error_kind=data.get("error_kind"),
            note=str(data.get("note", "")),
            timings=timings or None,
            timestamp=str(data.get("timestamp", "")),
        )


@dataclass(slots=True)
class BenchSummary:
    total: int
    completed: int
    failures: int
    p50: float
    p95: float
    max_seconds: float
    p50_without_first: float | None = None
    error_counts: dict[str, int] = field(
        default_factory=lambda: {k: 0 for k in ERROR_KINDS}
    )
    timings_avg: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "completed": self.completed,
            "failures": self.failures,
            "p50": round(self.p50, 4),
            "p95": round(self.p95, 4),
            "max": round(self.max_seconds, 4),
            "p50_without_first": (
                round(self.p50_without_first, 4)
                if self.p50_without_first is not None
                else None
            ),
            "error_counts": dict(self.error_counts),
            "timings_avg": {k: round(v, 1) for k, v in self.timings_avg.items()},
        }


def percentile(values: list[float], share: float) -> float:
    """Nearest-rank percentile matching tools/flow.py:
    position = ceil(share * n), counted from 1 (10 runs: p50 = 5th, p95 = 10th).
    """
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, max(0, math.ceil(share * len(ordered) - 1e-9) - 1))
    return float(ordered[index])


def sparkline(values: list[float]) -> str:
    """Render a list of durations as a single-line Unicode sparkline."""
    if not values:
        return ""
    lo = min(values)
    hi = max(values)
    span = hi - lo
    if span <= 1e-9:
        return SPARK_BLOCKS[1] * len(values)
    chars: list[str] = []
    max_idx = len(SPARK_BLOCKS) - 1
    for val in values:
        ratio = (val - lo) / span
        idx = min(max_idx, max(0, round(ratio * max_idx)))
        chars.append(SPARK_BLOCKS[idx])
    return "".join(chars)


def summarize(records: list[CallRecord], target_n: int | None = None) -> BenchSummary:
    completed = len(records)
    total = target_n if target_n is not None else completed
    error_counts = {k: 0 for k in ERROR_KINDS}
    failures = 0

    for rec in records:
        if not rec.ok:
            failures += 1
            kind = rec.error_kind
            if kind in error_counts:
                error_counts[kind] += 1
            elif rec.status >= 500:
                error_counts["http_5xx"] += 1
            elif 400 <= rec.status < 500:
                error_counts["http_4xx"] += 1
            else:
                error_counts["connect"] += 1

    ok_seconds = [r.seconds for r in records if r.ok]
    sample_seconds = ok_seconds if ok_seconds else [r.seconds for r in records]

    p50_val = percentile(sample_seconds, 0.50) if sample_seconds else 0.0
    p95_val = percentile(sample_seconds, 0.95) if sample_seconds else 0.0
    max_val = max(sample_seconds) if sample_seconds else 0.0

    # First-call-excluded p50: exclude record with i == 1 (or index 0)
    after_first_ok = [r.seconds for r in records if r.i > 1 and r.ok]
    if not after_first_ok and len(records) > 1:
        after_first_ok = [r.seconds for r in records if r.i > 1]
    p50_no_first: float | None = (
        percentile(after_first_ok, 0.50) if after_first_ok else None
    )

    # Timings average across responses that contain a timings dict
    step_lists: dict[str, list[float]] = {}
    for rec in records:
        if rec.timings:
            for k, v in rec.timings.items():
                if isinstance(v, (int, float)):
                    step_lists.setdefault(k, []).append(float(v))

    ordered_keys = [k for k in TIMING_ORDER if k in step_lists] + [
        k for k in step_lists if k not in TIMING_ORDER
    ]
    timings_avg = {
        k: sum(step_lists[k]) / len(step_lists[k]) for k in ordered_keys
    }

    return BenchSummary(
        total=total,
        completed=completed,
        failures=failures,
        p50=p50_val,
        p95=p95_val,
        max_seconds=max_val,
        p50_without_first=p50_no_first,
        error_counts=error_counts,
        timings_avg=timings_avg,
    )


def format_timings_line(timings_avg: dict[str, float]) -> str:
    """Format timings average dict as '단계 평균: classify 0 · data 22 · answer 1080 · total 1130 ms'."""
    if not timings_avg:
        return ""
    parts = [
        f"{key.removesuffix('_ms')} {val:.0f}"
        for key, val in timings_avg.items()
    ]
    return "단계 평균: " + " · ".join(parts) + " ms"


def format_error_breakdown(error_counts: dict[str, int]) -> str:
    """Format non-zero error counts, e.g. 'connect 1 · timeout 1 · http_5xx 2'."""
    non_zero = [f"{k} {v}" for k, v in error_counts.items() if v > 0]
    if not non_zero:
        return ""
    return ", ".join(non_zero)
