from __future__ import annotations

import json
from pathlib import Path

from tbench.cli import main
from tbench.redact import parse_headers, redact_headers, redact_obj, redact_text
from tbench.runner import run_benchmark
from tbench.stats import percentile, sparkline


def test_percentile_nearest_rank_1_to_10() -> None:
    """R1: 1~10초 열 개 → p50=5.0, p95=10.0으로 nearest-rank 고정."""
    values = [float(x) for x in range(1, 11)]
    assert percentile(values, 0.50) == 5.0
    assert percentile(values, 0.95) == 10.0
    assert percentile([3.0, 1.0, 2.0, 5.0, 4.0], 0.50) == 3.0
    assert percentile([3.0, 1.0, 2.0, 5.0, 4.0], 0.95) == 5.0
    assert percentile([], 0.50) == 0.0


def test_r1_and_r7_fail_every_third_call(fake_server) -> None:
    """R1 · R7: 가짜 서버(3번째마다 500) n=6 → 실패 2 (http_5xx=2)."""
    url = fake_server.configure(fail_every_n=3, fail_status=500)
    records, summary = run_benchmark(url, n=6)
    assert len(records) == 6
    assert summary.total == 6
    assert summary.failures == 2
    assert summary.error_counts["http_5xx"] == 2
    assert summary.error_counts["connect"] == 0
    assert summary.error_counts["timeout"] == 0
    assert summary.error_counts["http_4xx"] == 0


def test_r6_first_call_slow_and_warmup(fake_server) -> None:
    """R6: 첫 응답만 느릴 때 1번 줄에 first call 표시, 첫 호출 제외 p50 분리, --warmup 1이면 시간 목록에서 빠짐."""
    url = fake_server.configure(first_call_delay_seconds=0.35, delay_seconds=0.02)
    records, summary = run_benchmark(url, n=3, warmup=0)
    assert "first call" in records[0].note
    assert records[0].seconds >= 0.30
    assert records[1].seconds < 0.20
    assert summary.p50_without_first is not None
    assert summary.p50_without_first < 0.20

    # With warmup=1, the slow first call is consumed during warmup
    url = fake_server.configure(first_call_delay_seconds=0.35, delay_seconds=0.02)
    warm_records, warm_summary = run_benchmark(url, n=3, warmup=1)
    assert len(warm_records) == 3
    assert all(r.seconds < 0.20 for r in warm_records)
    assert warm_summary.max_seconds < 0.20


def test_r7_error_kinds_connect_timeout_4xx_5xx(fake_server, closed_port_url: str) -> None:
    """R7: connect · timeout · http_5xx · http_4xx 네 가지 실패 원인 분류."""
    # 1. connect
    _, s_conn = run_benchmark(closed_port_url, n=2, timeout=0.5)
    assert s_conn.failures == 2
    assert s_conn.error_counts["connect"] == 2

    # 2. timeout
    url_slow = fake_server.configure(delay_seconds=0.40)
    _, s_time = run_benchmark(url_slow, n=2, timeout=0.08)
    assert s_time.failures == 2
    assert s_time.error_counts["timeout"] == 2

    # 3. http_4xx
    url_400 = fake_server.configure(always_status=400, delay_seconds=0.0)
    _, s_4xx = run_benchmark(url_400, n=2)
    assert s_4xx.failures == 2
    assert s_4xx.error_counts["http_4xx"] == 2

    # 4. http_5xx
    url_500 = fake_server.configure(always_status=503, delay_seconds=0.0)
    _, s_5xx = run_benchmark(url_500, n=2)
    assert s_5xx.failures == 2
    assert s_5xx.error_counts["http_5xx"] == 2


def test_r8_header_parsing_and_redaction(fake_server) -> None:
    """R8: --header 파싱 및 Authorization · sk- 키 마스킹."""
    raw = ["Authorization: Bearer sk-test1234567890abcdef", "X-Custom: hello"]
    headers = parse_headers(raw)
    assert headers["Authorization"] == "Bearer sk-test1234567890abcdef"
    assert headers["X-Custom"] == "hello"

    masked = redact_headers(headers)
    assert masked["Authorization"] == "***"
    assert masked["X-Custom"] == "hello"
    assert "sk-test" not in json.dumps(redact_obj({"headers": headers, "token": "sk-secret999"}))
    assert "sk-test" not in redact_text("key is sk-test1234567890abcdef")

    url = fake_server.configure()
    run_benchmark(url, n=1, headers=headers)
    assert fake_server.behavior.received_headers[0].get("Authorization") == "Bearer sk-test1234567890abcdef"


def test_plain_cli_output(fake_server, tmp_path: Path, capsys) -> None:
    """R1: tbench <url> --body-file x.json -n 5 --plain 실행 확인."""
    body_path = tmp_path / "req.json"
    body_path.write_text(json.dumps({"question": "VPN 안 돼요"}), encoding="utf-8")
    url = fake_server.configure(
        fail_every_n=3,
        fail_status=500,
        timings={"classify_ms": 0, "data_ms": 20, "answer_ms": 100, "total_ms": 120},
    )
    code = main([url, "--body-file", str(body_path), "-n", "6", "--plain"])
    assert code == 0
    out = capsys.readouterr().out
    assert "first call" in out
    assert "완료 6/6" in out
    assert "실패 2" in out
    assert "p50" in out and "p95" in out and "max" in out
    assert "첫 호출 제외 p50" in out
    assert "http_5xx 2" in out
    assert "단계 평균:" in out
    assert len(sparkline([0.1, 0.2, 0.3])) == 3
