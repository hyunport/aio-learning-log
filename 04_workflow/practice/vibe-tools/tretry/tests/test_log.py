import json

from datetime import datetime, timedelta, timezone

from tretry.log import Logger, breaker_open, rank_targets, read_log, redact, stats


def test_redact_secret_patterns():
    value = "?api_key=secret123 Authorization: Bearer sk-abc token=tok password=pw"
    cleaned = redact(value)
    for secret in ("secret123", "sk-abc", "tok ", "password=pw"):
        assert secret not in cleaned
    assert "api_key=***" in cleaned


def test_logger_redacts_url_and_error_and_appends_jsonl(tmp_path):
    path = tmp_path / "nested" / "events.jsonl"
    logger = Logger(path)
    for attempt in range(1, 4):
        logger.write(run="run-1", kind="http", target="GET https://x/?api_key=secret123",
                     attempt=attempt, started=attempt, seconds=0.1, ok=attempt == 3,
                     error="Bearer sk-abc" if attempt != 3 else "", status=500 if attempt != 3 else 201,
                     waited=0, final=attempt == 3, result="ok" if attempt == 3 else "")
    data = path.read_text()
    assert "secret123" not in data and "sk-abc" not in data and "api_key=***" in data
    rows = read_log(path)
    assert len(rows) == 3 and [row["attempt"] for row in rows] == [1, 2, 3]
    assert rows[-1]["final"] is True


def test_read_log_skips_bad_lines(tmp_path):
    path = tmp_path / "log.jsonl"
    path.write_text('{"ok": true}\nnot json\n')
    assert read_log(path) == [{"ok": True}]


def test_rank_targets_prioritizes_failed_attempts():
    rows = [
        {"target": "A", "run": "a1", "ok": False},
        {"target": "A", "run": "a1", "ok": False},
        {"target": "A", "run": "a1", "ok": True},
        {"target": "B", "run": "b1", "ok": True},
        {"target": "A", "run": "a2", "ok": False, "fallback": True},
    ]
    assert rank_targets(rows) == [
        {"target": "A", "runs": 2, "failed": 2},
        {"target": "B", "runs": 1, "failed": 0},
    ]


def test_stats_aggregates_run_metrics():
    rows = []

    def add(target, run, attempt, ok, started, seconds, *, final=False, result="", fallback=False):
        rows.append({"target": target, "run": run, "attempt": attempt, "ok": ok, "started": started,
                     "seconds": seconds, "final": final, "result": result, "fallback": fallback})

    for attempt, offset in enumerate((0.0, 0.6, 1.8), 1):
        add("A", "a1", attempt, False, offset, 0.1)
    add("A", "a1", 0, True, 2.4, 0.1, final=True, result="ok by the fallback", fallback=True)
    add("A", "a2", 1, False, 0.0, 0.1)
    add("A", "a2", 2, True, 0.6, 0.1, final=True, result="ok")
    add("A", "a3", 1, True, 0.0, 0.1, final=True, result="ok")
    add("B", "b1", 1, True, 0.0, 0.2, final=True, result="ok")
    result = stats(rows)
    assert result[0] == {"target": "A", "runs": 3, "ok_percent": 67, "tries_per_run": 2.0,
                         "failed": 4, "fallbacks": 1, "p95_seconds": 2.5}
    assert result[1]["target"] == "B"


def test_breaker_checks_last_recent_attempts_and_ignores_fallbacks():
    now = datetime.now(timezone.utc)
    stamp = (now - timedelta(seconds=30)).isoformat()
    rows = [{"at": stamp, "target": "A", "attempt": n, "ok": False} for n in range(1, 6)]
    assert breaker_open(rows, "A", 5, now=now)
    old = (now - timedelta(seconds=70)).isoformat()
    assert not breaker_open([{**row, "at": old} for row in rows], "A", 5, now=now)
    assert not breaker_open([{**row, "fallback": True} for row in rows], "A", 5, now=now)
