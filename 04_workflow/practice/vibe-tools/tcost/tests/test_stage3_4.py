"""Tests for Engine Stages 3 & 4: workflow inspection (R4), model comparison (R7),
budget calculation (R9), JSON & max-usd gate exit codes (R10), folder classification (R11),
and unknown model error handling (R12).
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from tcost import cli, workflow

LAB75 = Path("/home/playdataport5325/port-aio/aio-01d4-stu/Last3Mon/75")


def test_r4_workflow_inspection(capsys: pytest.CaptureFixture[str]) -> None:
    baseline = LAB75 / "reference" / "baseline-cost.json"
    lean = LAB75 / "reference" / "lab02-example1-lean.json"

    base_steps = {s["node"]: s for s in workflow.inspect_workflow(baseline)}
    lean_steps = {s["node"]: s for s in workflow.inspect_workflow(lean)}

    # R4 check: baseline Answer > 1,000 tokens (1670), lean Answer < 200 tokens (75)
    assert base_steps["Answer"]["tokens"] == 1670
    assert base_steps["Answer"]["tokens"] > 1000
    assert lean_steps["Answer"]["tokens"] == 75
    assert lean_steps["Answer"]["tokens"] < 200
    assert lean_steps["Answer"]["max_completion_tokens"] == 200

    rc = cli.main(["workflow", str(baseline), str(lean)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "baseline-cost.json · Answer" in out
    assert "lab02-example1-lean.json · Answer" in out
    assert "고정 지시문" in out


def test_r7_compare_models(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text("Answer in Korean in at most 3 sentences.", encoding="utf-8")

    rc = cli.main(
        [
            "compare",
            str(prompt_file),
            "--model",
            "gpt-4.1-mini",
            "--model",
            "gpt-5.4-nano",
            "--out",
            "60",
        ]
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "cheaper than gpt-4.1-mini" in out


def test_r9_budget_calls_per_day(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text("Answer in Korean in at most 3 sentences." * 10, encoding="utf-8")

    rc = cli.main(["budget", "$1.0", str(prompt_file), "--out", "50", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    by_model = {m["model"]: m["calls_per_day"] for m in data["models"]}
    assert by_model["gpt-5.4-nano"] > by_model["gpt-4.1-mini"]


def test_r10_json_and_max_usd_exit_codes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    long_req = json.loads((LAB75 / "requests" / "long-printer.json").read_text(encoding="utf-8"))
    long_txt = tmp_path / "long.txt"
    long_txt.write_text(long_req["question"], encoding="utf-8")

    # R10: long text with --out 200 --max-usd 0.0002 -> exit code 1
    rc_over = cli.main(["count", str(long_txt), "--out", "200", "--max-usd", "0.0002", "--json"])
    assert rc_over == 1
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["exceeded_max_usd"] is True

    # Under threshold -> exit code 0
    rc_ok = cli.main(["count", str(long_txt), "--out", "200", "--max-usd", "0.05", "--json"])
    assert rc_ok == 0
    parsed_ok = json.loads(capsys.readouterr().out)
    assert parsed_ok["exceeded_max_usd"] is False


def test_r11_folder_classification() -> None:
    # R11: cases/lab01.json and README.md -> skipped; reference/*.json -> workflow; runs/*.json -> report
    assert workflow.classify_file(LAB75 / "cases" / "lab01.json") == "skipped"
    assert workflow.classify_file(LAB75 / "README.md") == "skipped"
    assert workflow.classify_file(LAB75 / "reference" / "baseline-cost.json") == "workflow"
    assert workflow.classify_file(LAB75 / "runs" / "lab03-20261029-152926.json") == "report"

    scan = workflow.scan_paths([LAB75 / "cases", LAB75 / "reference", LAB75 / "runs"])
    assert len(scan["workflow_files"]) == 7
    assert len(scan["report_files"]) >= 1
    assert any("lab01.json" in f for f in scan["skipped_files"])


def test_r12_unknown_model_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = tmp_path / "x.txt"
    p.write_text("Hello world", encoding="utf-8")

    # R12: unknown model gpt-4.1-nano -> exit code 2, lists gpt-5.4-nano
    rc = cli.main(["count", str(p), "--model", "gpt-4.1-nano"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "gpt-4.1-nano" in err
    assert "gpt-5.4-nano" in err
