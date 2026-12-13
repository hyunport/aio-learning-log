from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Label, OptionList, Static
from textual.widgets.option_list import Option

from tbench.cli import format_summary_line, run_plain_cli
from tbench.redact import parse_headers, redact_text
from tbench.runner import load_body_bytes, run_benchmark
from tbench.stats import (
    BenchSummary,
    CallRecord,
    format_error_breakdown,
    format_timings_line,
    sparkline,
    summarize,
)
from tbench.storage import (
    append_jsonl_log,
    build_report,
    compare_reports,
    format_history_table,
    list_history,
    save_report,
)


def discover_request_files(custom_dir: str | Path | None = None) -> list[Path]:
    """Find candidate request JSON files from custom_dir, ./requests, course folders, or turl."""
    candidates: list[Path] = []
    search_dirs: list[Path] = []

    if custom_dir:
        search_dirs.append(Path(custom_dir).expanduser())
    else:
        search_dirs.append(Path.cwd() / "requests")
        search_dirs.append(Path.home() / "aio-01d4-stu" / "Last3Mon" / "72" / "requests")
        search_dirs.append(Path.home() / "port-aio" / "aio-01d4-stu" / "Last3Mon" / "72" / "requests")
        search_dirs.append(Path.home() / "vibe" / "turl")
        search_dirs.append(Path.home() / ".turl")

    seen: set[Path] = set()
    for d in search_dirs:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            resolved = f.resolve()
            if resolved not in seen and f.is_file():
                seen.add(resolved)
                candidates.append(f)
    return candidates


class TBenchApp(App[int]):
    CSS = """
    Screen {
        layout: vertical;
        padding: 0 1;
    }
    #main-box {
        border: round $primary;
        padding: 0 1;
        height: 1fr;
    }
    #sparkline-label {
        color: $accent;
        height: 1;
        text-style: bold;
    }
    #summary-label {
        height: 1;
        color: $text;
    }
    #error-label {
        height: 1;
        color: $error;
    }
    #calls-table {
        height: 1fr;
        margin: 1 0;
    }
    #timings-label {
        height: 1;
        color: $success;
    }
    #info-panel {
        border: solid $secondary;
        padding: 0 1;
        max-height: 10;
        overflow-y: auto;
    }
    #requests-list {
        border: solid $accent;
        max-height: 10;
    }
    #keys-label {
        height: 1;
        color: $text-muted;
    }
    .hidden {
        display: none;
    }
    """

    BINDINGS = [
        Binding("space", "rerun", "재실행"),
        Binding("d", "run_demo", "데모(가짜서버)"),
        Binding("s", "save_result", "저장"),
        Binding("c", "compare_recent", "비교"),
        Binding("h", "show_history", "기록"),
        Binding("r", "pick_request", "요청 고르기"),
        Binding("q", "quit_app", "끝"),
    ]

    def __init__(
        self,
        *,
        url: str,
        body_file: str | None = None,
        n: int = 10,
        warmup: int = 0,
        timeout: float = 30.0,
        concurrency: int = 1,
        headers: dict[str, str] | None = None,
        method: str = "POST",
        save_path: str | None = None,
        log_path: str | None = None,
        requests_dir: str | None = None,
    ) -> None:
        super().__init__()
        self.url = url
        self.body_file = body_file
        self.n = n
        self.warmup = warmup
        self.timeout = timeout
        self.concurrency = concurrency
        self.headers = headers or {}
        self.method = method.upper()
        self.save_path = save_path
        self.log_path = log_path
        self.requests_dir = requests_dir

        self.records: list[CallRecord] = []
        self.summary: BenchSummary = summarize([], target_n=n)
        self.last_report: dict[str, Any] | None = None
        self.last_saved_path: Path | None = None
        self.request_files: list[Path] = []
        self._stop_requested = False

    def _title_text(self) -> str:
        parsed = urlparse(self.url)
        path_part = parsed.path or self.url
        body_note = f" · {Path(self.body_file).name}" if self.body_file else ""
        return f"tbench · {self.method} {path_part}{body_note} · {self.n}회 · 동시 {self.concurrency}"

    def compose(self) -> ComposeResult:
        with Vertical(id="main-box") as box:
            box.border_title = self._title_text()
            yield Label("", id="sparkline-label")
            yield Label(format_summary_line(self.summary), id="summary-label")
            yield Label("", id="error-label", classes="hidden")
            yield DataTable(id="calls-table")
            yield Label("", id="timings-label", classes="hidden")
            yield OptionList(id="requests-list", classes="hidden")
            yield Static("", id="info-panel", classes="hidden")
            yield Label("[Space] 재실행  [d] 데모  [r] 요청 고르기  [s] 저장  [c] 비교  [h] 기록  [q] 끝", id="keys-label")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#calls-table", DataTable)
        table.add_columns("#", "상태", "시간", "메모")
        table.cursor_type = "row"
        if self.url:
            self.start_benchmark()

    def start_benchmark(self) -> None:
        self.records.clear()
        self.summary = summarize([], target_n=self.n)
        self.last_report = None

        box = self.query_one("#main-box", Vertical)
        box.border_title = self._title_text()

        table = self.query_one("#calls-table", DataTable)
        table.clear()
        self.query_one("#sparkline-label", Label).update("")
        self.query_one("#summary-label", Label).update(format_summary_line(self.summary))
        self.query_one("#error-label", Label).add_class("hidden")
        self.query_one("#timings-label", Label).add_class("hidden")

        if self.log_path:
            Path(self.log_path).expanduser().unlink(missing_ok=True)

        self._run_worker()

    @work(thread=True, exclusive=True)
    def _run_worker(self) -> None:
        try:
            body_bytes = load_body_bytes(self.body_file)
        except Exception as exc:
            self.call_from_thread(self._show_info, f"본문 로드 오류: {redact_text(str(exc))}")
            return

        started_at = dt.datetime.now(dt.timezone.utc).isoformat()

        def _on_record(rec: CallRecord, _all: list[CallRecord]) -> None:
            if self.log_path:
                append_jsonl_log(self.log_path, rec)
            self.call_from_thread(self._on_call_record, rec)

        records, summary = run_benchmark(
            self.url,
            n=self.n,
            method=self.method,
            body_bytes=body_bytes,
            headers=self.headers,
            timeout=self.timeout,
            warmup=self.warmup,
            concurrency=self.concurrency,
            on_record=_on_record,
            should_stop=lambda: self._stop_requested,
        )

        report = build_report(
            url=self.url,
            method=self.method,
            body_bytes=body_bytes,
            body_file=self.body_file,
            n=self.n,
            concurrency=self.concurrency,
            warmup=self.warmup,
            headers=self.headers,
            started_at=started_at,
            records=records,
            summary=summary,
        )
        self.call_from_thread(self._on_benchmark_finished, report)

    def _on_call_record(self, rec: CallRecord) -> None:
        self.records.append(rec)
        self.summary = summarize(self.records, target_n=self.n)

        table = self.query_one("#calls-table", DataTable)
        status_str = str(rec.status) if rec.status else "ERR"
        table.add_row(
            str(rec.i),
            status_str,
            f"{rec.seconds:.2f}s",
            rec.note,
            key=str(rec.i),
        )

        spark_str = sparkline([r.seconds for r in self.records])
        self.query_one("#sparkline-label", Label).update(spark_str)
        self.query_one("#summary-label", Label).update(format_summary_line(self.summary))

        err_line = format_error_breakdown(self.summary.error_counts)
        err_widget = self.query_one("#error-label", Label)
        if err_line:
            err_widget.update(f"실패 종류: {err_line}")
            err_widget.remove_class("hidden")
        else:
            err_widget.add_class("hidden")

        timings_line = format_timings_line(self.summary.timings_avg)
        timings_widget = self.query_one("#timings-label", Label)
        if timings_line:
            timings_widget.update(timings_line)
            timings_widget.remove_class("hidden")
        else:
            timings_widget.add_class("hidden")

    def _on_benchmark_finished(self, report: dict[str, Any]) -> None:
        self.last_report = report
        if self.save_path:
            saved = save_report(report, self.save_path, record_history=True)
            self.last_saved_path = saved
            self._show_info(f"자동 저장됨: {saved}")

    def _show_info(self, text: str) -> None:
        panel = self.query_one("#info-panel", Static)
        panel.update(text)
        panel.remove_class("hidden")

    def action_save_result(self) -> None:
        if not self.last_report:
            self._show_info("아직 완료된 측정 결과가 없습니다.")
            return
        saved = save_report(self.last_report, self.save_path, record_history=True)
        self.last_saved_path = saved
        self._show_info(f"저장됨: {saved}")

    def action_show_history(self) -> None:
        items = list_history(limit=10)
        self._show_info(format_history_table(items))

    def action_compare_recent(self) -> None:
        items = list_history(limit=2)
        if len(items) < 2:
            self._show_info("비교하려면 최소 2개의 저장된 기록이 필요합니다 ([s]로 저장하세요).")
            return
        file_after = items[0].get("_file")
        file_before = items[1].get("_file")
        if not file_before or not file_after:
            self._show_info("저장된 기록 파일 경로를 확인할 수 없습니다.")
            return
        _warnings, table = compare_reports(file_before, file_after)
        self._show_info(table)

    def action_pick_request(self) -> None:
        opt_list = self.query_one("#requests-list", OptionList)
        if not opt_list.has_class("hidden"):
            opt_list.add_class("hidden")
            return
        self.request_files = discover_request_files(self.requests_dir)
        opt_list.clear_options()
        if not self.request_files:
            self._show_info("선택할 요청 JSON 파일을 찾지 못했습니다 (requests/*.json).")
            return
        for idx, fpath in enumerate(self.request_files):
            opt_list.add_option(Option(f"{fpath.name} ({fpath.parent})", id=str(idx)))
        opt_list.highlighted = 0
        opt_list.remove_class("hidden")
        opt_list.focus()

    @on(OptionList.OptionSelected, "#requests-list")
    def _on_request_selected(self, event: OptionList.OptionSelected) -> None:
        opt_list = self.query_one("#requests-list", OptionList)
        opt_list.add_class("hidden")
        if event.option_id is None:
            return
        idx = int(event.option_id)
        if 0 <= idx < len(self.request_files):
            chosen = self.request_files[idx]
            self.body_file = str(chosen)
            self._show_info(f"요청 선택됨: {chosen.name}")
            self.start_benchmark()

    def action_rerun(self) -> None:
        self.start_benchmark()

    def action_run_demo(self) -> None:
        demo_url = ensure_demo_server()
        self.url = demo_url
        self.body_file = None
        if self.n < 15:
            self.n = 15
        self._show_info("내장 가짜 서버(데모)로 실시간 측정을 시작합니다 (OpenAI 비용 0).")
        self.start_benchmark()

    def action_quit_app(self) -> None:
        self._stop_requested = True
        self.exit(0)


_DEMO_SERVER_URL: str | None = None
_DEMO_LOCK = threading.Lock()


def ensure_demo_server() -> str:
    global _DEMO_SERVER_URL
    with _DEMO_LOCK:
        if _DEMO_SERVER_URL is not None:
            return _DEMO_SERVER_URL

        call_counter = {"n": 0}
        delays = [0.85, 0.25, 0.28, 0.22, 0.42, 0.24, 0.31, 0.95, 0.23, 0.26, 0.30, 0.22, 0.25, 0.35, 0.24]

        class DemoHandler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length > 0:
                    self.rfile.read(length)
                call_counter["n"] += 1
                idx = call_counter["n"]
                delay = delays[(idx - 1) % len(delays)]
                time.sleep(delay)
                total_ms = int(delay * 1000)
                ans_ms = max(10, total_ms - 35)
                payload = json.dumps(
                    {
                        "ok": True,
                        "route": "자동 답변",
                        "timings": {
                            "classify_ms": 5,
                            "data_ms": 20,
                            "answer_ms": ans_ms,
                            "review_ms": 10,
                            "total_ms": total_ms,
                        },
                    },
                    ensure_ascii=False,
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format: str, *args: Any) -> None:
                return

        srv = ThreadingHTTPServer(("127.0.0.1", 0), DemoHandler)
        t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        t.start()
        host, port = srv.server_address[:2]
        _DEMO_SERVER_URL = f"http://127.0.0.1:{port}/webhook/demo-helpdesk"
        return _DEMO_SERVER_URL


def run_tui_app(args: argparse.Namespace) -> int:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return run_plain_cli(args)
    if getattr(args, "demo", False):
        url = ensure_demo_server()
        body_file = None
        n_val = args.n if args.n != 10 else 15
    else:
        url = args.url or "http://localhost:5678/webhook/my-helpdesk"
        body_file = args.body_file
        n_val = args.n
        if not body_file:
            candidates = discover_request_files(getattr(args, "requests_dir", None))
            for cand in candidates:
                if cand.name == "faq-vpn.json":
                    body_file = str(cand)
                    break
            if not body_file and candidates:
                body_file = str(candidates[0])
    try:
        headers = parse_headers(args.header)
    except Exception as exc:
        print(f"오류: {redact_text(str(exc))}", file=sys.stderr)
        return 2

    app = TBenchApp(
        url=url,
        body_file=body_file,
        n=n_val,
        warmup=args.warmup,
        timeout=args.timeout,
        concurrency=args.concurrency,
        headers=headers,
        method=args.method,
        save_path=args.save,
        log_path=args.log,
        requests_dir=getattr(args, "requests_dir", None),
    )
    res = app.run()
    return int(res or 0)
