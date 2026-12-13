from __future__ import annotations

import asyncio
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from tops.app import OpsApp
from tops.cli import main
from tops.client import READ_ONLY, UnsafePathError, facts, post
from textual.widgets import DataTable, Input, Static, TabbedContent
from tops.tools import tool_lines
from tops.view import ask_lines, status_lines


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "data"


class FakeHandler(BaseHTTPRequestHandler):
    requests: list[tuple[str, dict]] = []
    response: object = None
    asks: dict[str, dict] = {}
    brief_response: dict = {}
    audit_response: dict = {}
    evaluation_response: dict = {}

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        self.requests.append((self.path, payload))
        if self.path == "/webhook/my-ops-ask":
            response = self.asks[payload["question"]]
        elif self.path == "/webhook/my-ops-brief":
            response = self.brief_response
        elif self.path == "/audit/list":
            response = self.audit_response
        elif self.path == "/webhook/my-ops-eval":
            if not payload.get("cases"):
                encoded = json.dumps({"error": "evaluation cases cannot be empty"}).encode()
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
                return
            response = self.evaluation_response
        else:
            response = self.response
        encoded = json.dumps(response, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, *args):
        pass


@pytest.fixture
def fake_server():
    FakeHandler.requests = []
    FakeHandler.response = json.loads((DATA / "facts.json").read_text())
    FakeHandler.asks = json.loads((DATA / "asks.json").read_text())
    FakeHandler.brief_response = json.loads((DATA / "brief.json").read_text())
    FakeHandler.audit_response = json.loads((DATA / "audit.json").read_text())
    FakeHandler.evaluation_response = json.loads((DATA / "eval.json").read_text())["pass"]
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
    thread = threading.Thread(
        target=lambda: server.serve_forever(poll_interval=0.01), daemon=True
    )
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_status_renders_overall_and_six_areas():
    rendered = status_lines(json.loads((DATA / "facts.json").read_text()))
    assert len(rendered) == 7
    assert rendered[0].startswith("🔴 overall red")
    assert "error rate 5.88%" in rendered[1]
    assert "unanswered 4.76%" in rendered[1]
    assert rendered[5].startswith("🟡 cost")


def test_null_source_is_unknown_not_zero():
    response = json.loads((DATA / "facts-cost-down.json").read_text())
    lines = status_lines(response)
    assert lines[5] == "⚪ cost source not answering"
    assert "0" not in lines[5]


def test_status_color_comes_from_health_without_recalculation():
    response = json.loads((DATA / "facts.json").read_text())
    response["health"]["cost"] = "green"
    assert status_lines(response)[5].startswith("🟢 cost")


def test_file_json_is_the_unchanged_response_copy():
    expected = json.loads((DATA / "facts.json").read_text())
    completed = subprocess.run(
        ["uv", "run", "tops", "status", "--file", str(DATA / "facts.json"), "--json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 4
    assert json.loads(completed.stdout) == expected


def test_from_and_to_are_forwarded_to_facts(fake_server):
    facts(fake_server, None, "2026-10-19", "2026-10-23")
    assert FakeHandler.requests == [
        ("/webhook/my-ops-facts", {"from": "2026-10-19", "to": "2026-10-23"})
    ]


def test_path_outside_read_only_list_is_blocked_before_request(fake_server):
    with pytest.raises(UnsafePathError):
        post(fake_server, "/dlq/update", {})
    with pytest.raises(UnsafePathError):
        post(fake_server, "/ops-reset", {})
    assert not FakeHandler.requests
    assert "/webhook/my-ops-facts" in READ_ONLY


def test_health_changes_from_server_are_used_as_given(fake_server):
    FakeHandler.response["health"]["cost"] = "green"
    result = facts(fake_server, None)
    assert status_lines(result)[5].startswith("🟢 cost")


def test_missing_n8n_returns_usage_error_without_crashing():
    completed = subprocess.run(
        ["uv", "run", "tops", "status"], cwd=ROOT, capture_output=True, text=True
    )
    assert completed.returncode == 2
    assert "Set --n8n or TOPS_N8N" in completed.stderr


def test_unreachable_n8n_returns_cannot_read_and_exit_one():
    completed = subprocess.run(
        ["uv", "run", "tops", "status", "--n8n", "http://127.0.0.1:1"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 1
    assert "cannot read" in completed.stderr


def test_non_red_facts_exit_zero(tmp_path):
    response = json.loads((DATA / "facts.json").read_text())
    response["overall"] = "yellow"
    path = tmp_path / "yellow.json"
    path.write_text(json.dumps(response), encoding="utf-8")
    completed = subprocess.run(
        ["uv", "run", "tops", "status", "--file", str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0


def test_ask_refusal_displays_area_router_and_reason(fake_server, monkeypatch, capsys):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    result = main(["ask", "DLQ 1번 다시 돌려 줘"])
    output = capsys.readouterr().out
    assert result == 0
    assert "[action · keyword] refused (read_only)" in output
    assert FakeHandler.requests == [
        ("/webhook/my-ops-ask", {"question": "DLQ 1번 다시 돌려 줘"})
    ]


def test_ask_llm_answer_displays_number_check(fake_server, monkeypatch, capsys):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    question = "이번 주에 AI 쓰는 데 얼마나 나갔어?"
    result = main(["ask", question])
    output = capsys.readouterr().out
    fixture = FakeHandler.asks[question]
    assert result == 0
    assert "[cost · llm] numbers ✔" in output
    assert fixture["answer"] in output
    assert ask_lines(fixture)[0] == "[cost · llm] numbers ✔"


def test_brief_prints_markdown_verbatim(fake_server, monkeypatch, capsys):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    result = main(["brief"])
    output = capsys.readouterr().out
    markdown = FakeHandler.brief_response["markdown"]
    assert result == 4
    assert output == markdown
    assert FakeHandler.requests == [("/webhook/my-ops-brief", {})]
    assert "| DLQ | 🔴 | 3건 (parked 2) |" in output


def test_tui_with_facts_file_isolates_unavailable_tabs():
    async def exercise():
        app = OpsApp(facts_file=str(DATA / "facts.json"))
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#areas-table", DataTable)
            assert table.row_count == 6
            assert table.has_focus
            assert "not available" in str(app.query_one("#ask-result", Static).content)
            assert "not available" in str(app.query_one("#audit-content", Static).content)
            assert "not available" in app.query_one("#brief-content").source
            await pilot.press("?")
            assert app.query_one(TabbedContent).active == "ask-pane"
            assert app.query_one("#ask-input", Input).has_focus

    asyncio.run(exercise())


def test_tui_loads_audit_and_handles_question(fake_server):
    async def exercise():
        app = OpsApp(n8n=fake_server, api=fake_server)
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#areas-table", DataTable)
            assert table.row_count == 6
            audit = str(app.query_one("#audit-content", Static).content)
            assert len(audit.splitlines()) == 3
            assert "refused (read_only)" in audit
            await pilot.press("?")
            question = "DLQ 1번 다시 돌려 줘"
            app.query_one("#ask-input", Input).value = question
            await pilot.press("enter")
            await pilot.pause()
            answer = str(app.query_one("#ask-result", Static).content)
            assert "[action · keyword] refused (read_only)" in answer

    asyncio.run(exercise())


def test_eval_pass_sends_golden_cases_and_displays_gate(fake_server, monkeypatch, capsys):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    FakeHandler.evaluation_response = json.loads((DATA / "eval.json").read_text())["pass"]
    FakeHandler.evaluation_response["min_score"] = 0.9
    result = main(["eval", str(DATA / "ops-golden.json"), "--min-score", "0.9"])
    output = capsys.readouterr().out
    assert result == 0
    assert "8/8 · score 1 · gate pass (min 0.9)" in output
    path, body = FakeHandler.requests[-1]
    assert path == "/webhook/my-ops-eval"
    assert len(body["cases"]) == 8
    assert body["min_score"] == 0.9


def test_eval_fail_lists_failed_case_and_returns_four(fake_server, monkeypatch, capsys, tmp_path):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    failure = json.loads((DATA / "eval.json").read_text())["fail"]
    FakeHandler.evaluation_response = failure
    cases_file = tmp_path / "cases.json"
    cases_file.write_text(json.dumps({"cases": [{"question": "알림이 몇 건 와 있어?", "area": "alerts"}]}))
    result = main(["eval", str(cases_file)])
    output = capsys.readouterr().out
    assert result == 4
    assert "gate fail" in output
    assert "✘ 알림이 몇 건 와 있어? · area_ok" in output


def test_eval_empty_cases_http_400_returns_usage_error(fake_server, monkeypatch, capsys, tmp_path):
    monkeypatch.setenv("TOPS_N8N", fake_server)
    cases_file = tmp_path / "empty.json"
    cases_file.write_text('{"cases": []}')
    with pytest.raises(SystemExit) as error:
        main(["eval", str(cases_file)])
    assert error.value.code == 2
    assert "evaluation cases cannot be empty" in capsys.readouterr().err
    assert FakeHandler.requests[-1] == ("/webhook/my-ops-eval", {"cases": []})


def test_audit_displays_three_fixture_events(fake_server, monkeypatch, capsys):
    monkeypatch.setenv("TOPS_API", fake_server)
    result = main(["audit"])
    output = capsys.readouterr().out
    assert result == 0
    assert output.splitlines()[0] == "3 question(s)"
    assert len(output.splitlines()) == 4
    assert "refused read_only" in output


def test_tools_summarize_tlog_and_report_missing_companions(monkeypatch, tmp_path):
    tlog = tmp_path / "tlog"
    tcheck = tmp_path / "tcheck"
    tlog.write_text(
        '#!/bin/sh\nprintf \'%s\\n\' "$@" > "$TOOL_ARGS_FILE"\n'
        'printf \'{"breaches":["error_rate","unanswered_rate"],"total_runs":357}\'\n'
    )
    tcheck.write_text("#!/bin/sh\nprintf 'usage: tcheck [-h] {check,gate,ui} ...\\n'\n")
    tlog.chmod(0o755)
    tcheck.chmod(0o755)
    monkeypatch.setattr(
        "tops.tools.shutil.which",
        lambda command: str(tlog) if command == "tlog" else str(tcheck),
    )
    args_file = tmp_path / "tlog-args.txt"
    monkeypatch.setenv("TOOL_ARGS_FILE", str(args_file))
    lines = tool_lines("http://localhost:8800")
    assert lines[0] == "tlog: breaches error_rate, unanswered_rate (357 runs)"
    assert lines[1].startswith("tcheck: installed (usage: tcheck")
    assert args_file.read_text().splitlines() == [
        "slo",
        "--url",
        "http://localhost:8800",
        "--from",
        "2026-10-26",
        "--to",
        "2026-10-30",
        "--json",
    ]

    monkeypatch.setattr("tops.tools.shutil.which", lambda _command: None)
    assert tool_lines(None) == ["tlog: not installed", "tcheck: not installed"]
