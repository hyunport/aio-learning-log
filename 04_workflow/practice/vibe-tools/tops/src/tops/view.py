"""Human-readable views for operations facts."""

from __future__ import annotations

from typing import Any


AREA_LABELS = {
    "runs": "runs",
    "alerts": "alerts",
    "dlq": "DLQ",
    "quality": "quality",
    "cost": "cost",
    "release": "release",
}
STATUS_ICONS = {"green": "🟢", "yellow": "🟡", "red": "🔴", "unknown": "⚪"}


def _number(value: Any, digits: int = 2) -> str:
    return f"{value * 100:.{digits}f}%"


def _health_icon(value: Any) -> str:
    return STATUS_ICONS.get(str(value).lower(), "⚪")


def status_lines(facts: dict) -> list[str]:
    """Render an overall line and one line for each of the six fact areas."""
    lines = [f"{_health_icon(facts.get('overall'))} overall {facts.get('overall', 'unknown')}"]
    health = facts.get("health", {})
    for area, label in AREA_LABELS.items():
        status = health.get(area, "unknown")
        data = facts.get(area)
        icon = _health_icon(status)
        if data is None:
            lines.append(f"{icon} {label} source not answering")
            continue
        if not isinstance(data, dict):
            lines.append(f"{icon} {label}")
            continue
        if area == "runs":
            details = _join(
                _ratio(data, "error_rate", "error rate"),
                _plain(data, "p95_ms", "p95", "ms"),
                _ratio(data, "unanswered_rate", "unanswered"),
            )
        elif area == "alerts":
            count = data.get("count")
            count_part = f"{count} alerts" if count is not None else None
            details = _join(count_part, _plain(data, "high", "high"))
        elif area == "dlq":
            details = _join(_plain(data, "size", "items"), _plain(data, "parked", "parked"))
        elif area == "quality":
            details = _join(
                _plain(data, "avg_score", "average score"),
                _plain(data, "last_score", "last score"),
                _plain(data, "quarantine", "quarantined"),
            )
        elif area == "cost":
            cost = data.get("cost_usd")
            daily = data.get("daily_usd")
            cost_part = f"${cost:.6f}" if isinstance(cost, (int, float)) else None
            daily_part = f"${daily:.2f} daily" if isinstance(daily, (int, float)) else None
            details = _join(cost_part, daily_part, _ratio(data, "used_ratio", "used"))
        else:
            canary = data.get("canary_percent")
            canary_part = f"canary {canary}%" if canary is not None else None
            details = _join(
                _plain(data, "active", "active"),
                _plain(data, "canary_release", "candidate"),
                canary_part,
                _ratio(data, "canary_repeat_rate", "canary repeat rate"),
            )
        lines.append(f"{icon} {label}" + (f" {details}" if details else ""))
    return lines


def ask_lines(result: dict) -> list[str]:
    """Render routing, refusal or number-check status, and the answer."""
    route = f"[{result['area']} · {result['router']}]"
    if result.get("refused"):
        decision = f"{route} refused ({result.get('reason') or 'unspecified'})"
    else:
        mark = "✔" if result.get("numbers_ok") is True else "✘"
        decision = f"{route} numbers {mark}"
    return [decision, result["answer"]]


def eval_lines(result: dict) -> list[str]:
    """Render the evaluation workflow's score, gate, and failed cases."""
    score = _display_number(result.get("score", "unknown"))
    minimum = _display_number(result.get("min_score", 0.9))
    lines = [
        f"{result.get('passed', 0)}/{result.get('total', 0)} · score {score} · "
        f"gate {result.get('gate', 'unknown')} (min {minimum})"
    ]
    for case in result.get("failed", []):
        if not isinstance(case, dict):
            continue
        failed_checks = [
            key for key in ("area_ok", "refused_ok", "number_ok", "grounded")
            if case.get(key) is False
        ]
        detail = ", ".join(failed_checks) or "failed"
        lines.append(f"✘ {case.get('question', '')} · {detail}")
    return lines


def audit_lines(result: dict) -> list[str]:
    """Render audit event count followed by question and routing details."""
    events = result.get("events", [])
    lines = [f"{len(events)} question(s)"]
    for event in events:
        if not isinstance(event, dict):
            continue
        detail = f"{event.get('question', '')} · {event.get('area', 'unknown')} · "
        detail += str(event.get("router", "unknown"))
        if event.get("refused"):
            detail += f" · refused {event.get('reason') or 'unknown'}"
        lines.append(detail)
    return lines


def _display_number(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}"
    return str(value)


def _join(*parts: str | None) -> str:
    return " · ".join(part for part in parts if part)


def _ratio(data: dict, key: str, label: str) -> str | None:
    value = data.get(key)
    if value is None or not isinstance(value, (int, float)):
        return None
    return f"{label} {_number(value)}"


def _plain(data: dict, key: str, label: str, suffix: str = "") -> str | None:
    value = data.get(key)
    if value is None:
        return None
    return f"{label} {value}{suffix}"
