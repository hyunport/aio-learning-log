from __future__ import annotations

import json
import time
from pathlib import Path

from tbench.cli import main
from tbench.runner import run_benchmark


def test_r4_concurrency_speedup(fake_server) -> None:
    """R4: 가짜 서버 지연 0.2초 × 6번: k=1 약 1.2초, k=3 약 0.4초."""
    url = fake_server.configure(delay_seconds=0.20)
    t0 = time.perf_counter()
    records_1, summary_1 = run_benchmark(url, n=6, concurrency=1)
    elapsed_1 = time.perf_counter() - t0
    assert len(records_1) == 6
    assert summary_1.failures == 0

    url = fake_server.configure(delay_seconds=0.20)
    t1 = time.perf_counter()
    records_3, summary_3 = run_benchmark(url, n=6, concurrency=3)
    elapsed_3 = time.perf_counter() - t1
    assert len(records_3) == 6
    assert summary_3.failures == 0

    assert elapsed_1 >= 1.10
    assert elapsed_3 < elapsed_1 * 0.65


def test_r9_timings_shown_only_when_present(fake_server, capsys) -> None:
    """R9: 응답 JSON에 timings가 있으면 단계별 평균 출력, 없으면 숨김."""
    url_with = fake_server.configure(
        timings={"classify_ms": 10, "data_ms": 20, "answer_ms": 500, "review_ms": 0, "total_ms": 530}
    )
    assert main([url_with, "-n", "2", "--plain"]) == 0
    out_with = capsys.readouterr().out
    assert "단계 평균:" in out_with
    assert "classify 10" in out_with
    assert "data 20" in out_with
    assert "answer 500" in out_with
    assert "total 530 ms" in out_with

    url_without = fake_server.configure(timings=None)
    assert main([url_without, "-n", "2", "--plain"]) == 0
    out_without = capsys.readouterr().out
    assert "단계 평균:" not in out_without


def test_r10_gate_max_p95_and_max_failures_exit_codes(fake_server, capsys) -> None:
    """R10: --max-p95 · --max-failures 기준 검사 시 PASS(0) · FAIL(1) 종료 코드."""
    url = fake_server.configure(delay_seconds=0.12)

    # Exceeds max-p95 -> FAIL (exit code 1)
    code_fail = main([url, "-n", "3", "--max-p95", "0.05"])
    out_fail = capsys.readouterr().out
    assert code_fail == 1
    assert "FAIL" in out_fail

    # Within max-p95 -> PASS (exit code 0)
    code_pass = main([url, "-n", "3", "--max-p95", "1.0"])
    out_pass = capsys.readouterr().out
    assert code_pass == 0
    assert "PASS" in out_pass

    # Max failures check
    url_err = fake_server.configure(delay_seconds=0.0, fail_every_n=2, fail_status=500)
    code_f_fail = main([url_err, "-n", "4", "--max-failures", "1"])
    out_f_fail = capsys.readouterr().out
    assert code_f_fail == 1
    assert "FAIL" in out_f_fail

    code_f_pass = main([url_err, "-n", "4", "--max-failures", "2"])
    out_f_pass = capsys.readouterr().out
    assert code_f_pass == 0
    assert "PASS" in out_f_pass


def test_r12_profile_save_and_run_from_another_folder(fake_server, tmp_path: Path, monkeypatch, capsys) -> None:
    """R12: tbench profile save <이름> <url> --body-file ... 후 다른 폴더에서 tbench run <이름> 실행."""
    monkeypatch.setenv("TBENCH_HOME", str(tmp_path / "home"))
    work_dir = tmp_path / "work"
    other_dir = tmp_path / "other"
    work_dir.mkdir()
    other_dir.mkdir()

    req_file = work_dir / "vpn.json"
    req_file.write_text(json.dumps({"question": "VPN 프로필 질문"}), encoding="utf-8")

    url = fake_server.configure()
    monkeypatch.chdir(work_dir)
    assert main(["profile", "save", "vpn", url, "--body-file", "vpn.json", "-n", "3"]) == 0
    capsys.readouterr()

    # Move to another directory and run profile by name
    monkeypatch.chdir(other_dir)
    assert main(["run", "vpn", "--plain"]) == 0
    out = capsys.readouterr().out
    assert "완료 3/3" in out
    assert len(fake_server.behavior.received_bodies) == 3
    sent_payload = json.loads(fake_server.behavior.received_bodies[0].decode("utf-8"))
    assert sent_payload["question"] == "VPN 프로필 질문"
