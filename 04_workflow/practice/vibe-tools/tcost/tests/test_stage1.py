"""Tests for Engine Stage 1: prices, cost formula, date warnings, and local token counting."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import pytest

from tcost import cli, prices, tokens


def test_cost_formula_and_rounding() -> None:
    table = prices.load()
    # R1: 1,000 input tokens on gpt-4.1-mini ($0.40/1M) -> $0.0004 (1x), $0.40 (1,000x)
    c1 = prices.cost("gpt-4.1-mini", 1000, 0, table)
    assert c1 == 0.0004
    rows = prices.estimate_all(1000, 0, table, models_filter=["gpt-4.1-mini"])
    assert rows[0]["cost_1_usd"] == 0.0004
    assert rows[0]["cost_1000_usd"] == 0.4

    # R2: 1,000 input tokens + 100 output tokens on gpt-4.1-mini ($0.40 in, $1.60 out) -> $0.00056
    c2 = prices.cost("gpt-4.1-mini", 1000, 100, table)
    assert c2 == 0.00056


def test_price_warnings() -> None:
    table = prices.load()
    # Within 30 days -> no warning
    assert prices.warning(table, today=date(2026, 10, 29)) is None
    # 45 days later -> warning (R3)
    w_stale = prices.warning(table, today=date(2026, 12, 12))
    assert w_stale is not None
    assert "45" in w_stale or "30" in w_stale

    # Missing checked date -> warning (R3)
    no_date_table = {"models": table["models"]}
    w_missing = prices.warning(no_date_table, today=date(2026, 10, 29))
    assert w_missing is not None
    assert "checked" in w_missing


def test_local_token_counting_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = tmp_path / "short.txt"
    p.write_text("Answer in Korean in at most 3 sentences.", encoding="utf-8")
    tok = tokens.count_file(p)
    assert tok > 0

    rc = cli.main(["count", str(p), "--out", "100"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "gpt-4.1-mini" in out
    assert "gpt-5.4-nano" in out
