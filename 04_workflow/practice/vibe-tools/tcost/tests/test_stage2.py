"""Tests for Engine Stage 2: report usage aggregation, skipped counts, and monthly projections."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from tcost import cli, usage


def test_usage_aggregation_and_monthly_projection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report_file = tmp_path / "lab03-20261028-153000.json"
    # R5: 3 results (one is 400 error -> requests 2, skipped 1)
    # R6: 2 requests, total $0.0007442, --per-day 1000 --days 22 -> $8.1862
    report_data = {
        "cases": "lab03.json",
        "webhook": "my-cost",
        "results": [
            {
                "case": "valid 1",
                "status": 200,
                "request": {"question": "Q1", "user": "이준호"},
                "response": {
                    "usage": {
                        "by_step": {
                            "classify": {
                                "model": "gpt-5.4-nano",
                                "prompt_tokens": 100,
                                "completion_tokens": 10,
                                "cost_usd": 0.0000325,
                            },
                            "answer": {
                                "model": "gpt-4.1-mini",
                                "prompt_tokens": 500,
                                "completion_tokens": 100,
                                "cost_usd": 0.00036,
                            },
                        }
                    }
                },
            },
            {
                "case": "valid 2",
                "status": 200,
                "request": {"question": "Q2", "user": "박서연"},
                "response": {
                    "usage": {
                        "by_step": {
                            "answer": {
                                "model": "gpt-4.1-mini",
                                "prompt_tokens": 479,
                                "completion_tokens": 100,
                                "cost_usd": 0.0003517,
                            }
                        }
                    }
                },
            },
            {
                "case": "bad request 400",
                "status": 400,
                "request": {"question": "", "user": "이준호"},
                "response": {"error": "question is required"},
            },
        ],
    }
    report_file.write_text(json.dumps(report_data, ensure_ascii=False), encoding="utf-8")

    summary = usage.collect_usage([tmp_path], per_day=1000, days=22)
    assert summary["requests"] == 2
    assert summary["calls"] == 3
    assert summary["skipped"] == 1
    assert summary["cost_usd"] == 0.0007442
    assert summary["avg_usd"] == 0.0003721
    assert summary["projected_month_usd"] == 8.1862
    assert "gpt-4.1-mini" in summary["by_model"]
    assert "gpt-5.4-nano" in summary["by_model"]
    assert "이준호" in summary["by_user"]
    assert "박서연" in summary["by_user"]
    assert "15:00" in summary["by_hour"]

    rc = cli.main(["usage", str(tmp_path), "--per-day", "1000", "--days", "22"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "requests: 2" in out
    assert "skipped: 1" in out
    assert "$8.1862" in out
