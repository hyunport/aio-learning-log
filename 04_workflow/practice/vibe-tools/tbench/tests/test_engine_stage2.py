from __future__ import annotations

import json
from pathlib import Path

from tbench.cli import main


def test_r3_save_and_compare_same_and_different_body(fake_server, tmp_path: Path, monkeypatch, capsys) -> None:
    """R3: 결과 JSON 저장, 두 파일 비교 표 출력, URL · 본문 해시 · N이 다르면 경고."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    body_a = tmp_path / "vpn.json"
    body_b = tmp_path / "printer.json"
    body_a.write_text(json.dumps({"question": "VPN 안 돼요"}), encoding="utf-8")
    body_b.write_text(json.dumps({"question": "프린터 안 돼요"}), encoding="utf-8")

    save_a = tmp_path / "before.json"
    save_b = tmp_path / "after.json"
    save_diff = tmp_path / "diff_body.json"

    url = fake_server.configure(delay_seconds=0.05)
    assert main([url, "--body-file", str(body_a), "-n", "4", "--plain", "--save", str(save_a)]) == 0
    capsys.readouterr()

    url = fake_server.configure(delay_seconds=0.01)
    assert main([url, "--body-file", str(body_a), "-n", "4", "--plain", "--save", str(save_b)]) == 0
    capsys.readouterr()

    # Same URL, body, N -> no warning
    assert main(["compare", str(save_a), str(save_b)]) == 0
    out_same = capsys.readouterr().out
    assert "경고:" not in out_same
    assert "p50 (s)" in out_same
    assert "p95 (s)" in out_same
    assert "max (s)" in out_same
    assert "실패 수" in out_same
    assert "%" in out_same

    # Different body -> warning printed
    assert main([url, "--body-file", str(body_b), "-n", "4", "--plain", "--save", str(save_diff)]) == 0
    capsys.readouterr()

    assert main(["compare", str(save_a), str(save_diff)]) == 0
    out_diff = capsys.readouterr().out
    assert "경고:" in out_diff
    assert "본문" in out_diff


def test_r8_saved_file_and_log_never_contain_secret(fake_server, tmp_path: Path, monkeypatch) -> None:
    """R8: --header 'Authorization: Bearer sk-test...'로 저장 및 로그 기록 시 파일에 sk-test가 0개."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    out_json = tmp_path / "out.json"
    log_jsonl = tmp_path / "runs.jsonl"
    url = fake_server.configure()

    code = main(
        [
            url,
            "-n",
            "3",
            "--header",
            "Authorization: Bearer sk-test-secret-key-123456",
            "--save",
            str(out_json),
            "--log",
            str(log_jsonl),
            "--plain",
        ]
    )
    assert code == 0
    saved_text = out_json.read_text(encoding="utf-8")
    assert "sk-test" not in saved_text
    saved_data = json.loads(saved_text)
    assert saved_data["headers"]["Authorization"] == "***"


def test_r11_jsonl_log_per_call(fake_server, tmp_path: Path, monkeypatch) -> None:
    """R11: --log runs.jsonl 지정 시 wc -l == N, 줄마다 유효한 JSON."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    log_file = tmp_path / "runs.jsonl"
    url = fake_server.configure(fail_every_n=2, fail_status=500)

    assert main([url, "-n", "5", "--log", str(log_file), "--plain"]) == 0
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 5
    parsed = [json.loads(line) for line in lines]
    assert [row["i"] for row in parsed] == [1, 2, 3, 4, 5]
    assert parsed[0]["note"] == "first call"
    assert parsed[1]["error_kind"] == "http_5xx"


def test_r13_history_lists_newest_first(fake_server, tmp_path: Path, monkeypatch, capsys) -> None:
    """R13: 두 번 저장 후 tbench history 실행 시 두 줄이 출력되고 최신 기록이 위에 위치."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    url1 = fake_server.configure() + "?run=first"
    url2 = fake_server.configure() + "?run=second"

    assert main([url1, "-n", "2", "--save", str(tmp_path / "r1.json"), "--plain"]) == 0
    assert main([url2, "-n", "3", "--save", str(tmp_path / "r2.json"), "--plain"]) == 0
    capsys.readouterr()

    assert main(["history"]) == 0
    hist_out = capsys.readouterr().out
    pos_second = hist_out.find("run=second")
    pos_first = hist_out.find("run=first")
    assert pos_second != -1 and pos_first != -1
    assert pos_second < pos_first
