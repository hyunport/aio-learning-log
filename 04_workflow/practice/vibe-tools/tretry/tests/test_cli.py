import json
from datetime import datetime, timedelta, timezone

from tretry.cli import main
from tretry.log import Logger
from tretry.retry import Outcome


def test_cli_success_passthrough(capsys, tmp_path):
    assert main(["--log", str(tmp_path / "log.jsonl"), "--", "echo", "--tries", "9"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "--tries 9\n"


def test_cli_usage_and_unretryable(capsys, tmp_path):
    assert main(["--help"]) == 0
    assert "usage: tretry" in capsys.readouterr().out
    assert main([]) == 2
    assert "put the command after --" in capsys.readouterr().err
    assert main(["--tries", "abc", "--", "true"]) == 2
    assert main(["--log", str(tmp_path / "log.jsonl"), "--", "no-such-cmd-xyz"]) == 3


def test_cli_json(capsys, tmp_path):
    assert main(["--json", "--backoff", "0", "--log", str(tmp_path / "log.jsonl"), "--", "false"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["exit_code"] == 1 and data["stopped"] == "exhausted" and len(data["attempts"]) == 3


def test_cli_timeout(capsys, tmp_path):
    assert main(["--tries", "1", "--timeout", "0.3", "--log", str(tmp_path / "log.jsonl"), "--", "sleep", "5"]) == 1
    assert "timeout 0.3s" in capsys.readouterr().err


def test_cli_fallback(capsys, tmp_path):
    assert main(["--tries", "2", "--backoff", "0", "--fallback", "echo cached", "--log", str(tmp_path / "log.jsonl"), "--", "false"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "cached\n" and "by the fallback" in captured.err


def test_cli_breaker_skips_command_and_runs_fallback(capsys, tmp_path):
    path = tmp_path / "breaker.jsonl"
    old = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()
    path.write_text("".join(json.dumps({"at": old, "run": f"old-{i}", "target": "false",
                                         "attempt": 1, "ok": False, "fallback": False}) + "\n"
                         for i in range(5)))
    code = main(["--log", str(path), "--breaker", "5", "--fallback", "echo queued", "--", "false"])
    captured = capsys.readouterr()
    assert code == 0 and captured.out == "queued\n"
    assert "breaker open" in captured.err and "#1" not in captured.err


def test_cli_stats_json(capsys, tmp_path):
    path = tmp_path / "stats.jsonl"
    logger = Logger(path)
    logger.write(run="r1", kind="command", target="cmd-a", attempt=1, started=0,
                 seconds=0.2, ok=True, final=True, result="ok")
    assert main(["stats", "--json", "--log", str(path)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["target"] == "cmd-a" and data[0]["runs"] == 1 and data[0]["ok_percent"] == 100


def test_cli_deadline_clamps_timeout(monkeypatch, tmp_path, capsys):
    seen = []

    def fake_command(argv, timeout):
        seen.append(timeout)
        return Outcome(False, True, "timeout")

    monkeypatch.setattr("tretry.cli.runners.command", fake_command)
    code = main(["--timeout", "3", "--deadline", "0.5", "--tries", "1",
                 "--log", str(tmp_path / "deadline.jsonl"), "--", "dummy"])
    capsys.readouterr()
    assert code == 1 and len(seen) == 1 and 0.49 < seen[0] <= 0.5
