"""Price table loading, staleness checking, and token cost calculation."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

DEFAULT_PRICES_PATH = Path(__file__).with_name("prices.json")


class UnknownModelError(ValueError):
    """Raised when a model is not present in the price table."""

    def __init__(self, model: str, known: list[str]) -> None:
        self.model = model
        self.known = list(known)
        known_str = ", ".join(self.known) if self.known else "(none)"
        super().__init__(
            f"Unknown model '{model}' (단가표에 없는 모델). Known models: {known_str}"
        )


def load(path: str | Path | None = None) -> dict[str, Any]:
    """Load the price table JSON from the given path or bundled default."""
    target = Path(path) if path is not None else DEFAULT_PRICES_PATH
    if not target.is_file():
        raise FileNotFoundError(f"Prices file not found: {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("models"), dict) or not data["models"]:
        raise ValueError(f"Invalid prices file (missing 'models'): {target}")
    return data


def warning(prices: dict[str, Any], today: date | str | None = None) -> str | None:
    """Return a warning message if the price table has no checked date or is older than 30 days."""
    checked_raw = prices.get("checked")
    if not checked_raw or not isinstance(checked_raw, str):
        return "WARNING: 단가 파일에 확인 날짜(checked)가 없습니다 (missing checked date)."
    try:
        checked_date = date.fromisoformat(checked_raw.strip()[:10])
    except ValueError:
        return f"WARNING: 단가 확인 날짜 형식이 올바르지 않습니다 ({checked_raw})."

    if today is None:
        today_date = date.today()
    elif isinstance(today, str):
        today_date = date.fromisoformat(today.strip()[:10])
    else:
        today_date = today

    days_elapsed = (today_date - checked_date).days
    if days_elapsed > 30:
        source = prices.get("source") or "unknown source"
        return (
            f"WARNING: 단가 확인일({checked_date.isoformat()}, {source})이 "
            f"{days_elapsed}일 지났습니다 (30일 초과)."
        )
    return None


def cost(
    model: str,
    in_tokens: int,
    out_tokens: int = 0,
    prices: dict[str, Any] | None = None,
) -> float:
    """Calculate the cost in USD rounded to 8 decimal places."""
    if in_tokens < 0 or out_tokens < 0:
        raise ValueError("Token counts must be non-negative")
    price_table = prices if prices is not None else load()
    models = price_table.get("models") or {}
    if model not in models:
        raise UnknownModelError(model, list(models.keys()))
    rates = models[model]
    in_rate = float(rates["input"])
    out_rate = float(rates["output"])
    raw = (in_tokens * in_rate + out_tokens * out_rate) / 1_000_000
    return round(raw, 8)


def estimate_all(
    in_tokens: int,
    out_tokens: int = 0,
    prices: dict[str, Any] | None = None,
    models_filter: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Return 1x and 1,000x cost rows for each selected model."""
    price_table = prices if prices is not None else load()
    models = price_table.get("models") or {}
    target_models = models_filter if models_filter else list(models.keys())
    rows: list[dict[str, Any]] = []
    for m in target_models:
        if m not in models:
            raise UnknownModelError(m, list(models.keys()))
        one_cost = cost(m, in_tokens, out_tokens, price_table)
        thousand_cost = round(one_cost * 1000, 8)
        rows.append(
            {
                "model": m,
                "in_tokens": in_tokens,
                "out_tokens": out_tokens,
                "input_per_1m": float(models[m]["input"]),
                "output_per_1m": float(models[m]["output"]),
                "cost_1_usd": one_cost,
                "cost_1000_usd": thousand_cost,
            }
        )
    return rows
