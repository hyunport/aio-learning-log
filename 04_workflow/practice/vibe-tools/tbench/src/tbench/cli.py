from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Sequence

from tbench.redact import parse_headers, redact_text
from tbench.runner import load_body_bytes, run_benchmark
from tbench.stats import (
    BenchSummary,
    CallRecord,
    format_error_breakdown,
    format_timings_line,
    sparkline,
)
from tbench.storage import (
    append_jsonl_log,
    build_report,
    compare_reports,
    evaluate_gate,
    format_history_table,
    list_history,
    load_profiles,
    save_profile,
    save_report,
)


def format_summary_line(summary: BenchSummary) -> str:
    base = (
        f"완료 {summary.completed}/{summary.total}   "
        f"실패 {summary.failures}   "
        f"p50 {summary.p50:.2f}s   "
        f"p95 {summary.p95:.2f}s   "
        f"max {summary.max_seconds:.2f}s"
    )
    if summary.p50_without_first is not None:
        base += f"  (첫 호출 제외 p50 {summary.p50_without_first:.2f}s)"
    return base


def format_plain_row(rec: CallRecord) -> str:
    mark = "✔" if rec.ok else "✘"
    status_str = str(rec.status) if rec.status else "ERR"
    note_part = f"   {rec.note}" if rec.note else ""
    return f"{mark} #{rec.i:<3d} {status_str:<5s} {rec.seconds:.2f}s{note_part}"


def build_bench_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tbench",
        description="HTTP/Webhook 응답 시간(p50 · p95 · max) 및 실패 원인 측정 도구",
    )
    parser.add_argument("url", nargs="?", help="호출할 HTTP/Webhook URL")
    parser.add_argument("--body-file", "-b", help="전송할 JSON 요청 본문 파일 경로")
    parser.add_argument("-n", "--count", dest="n", type=int, default=10, help="호출 횟수 (기본 10)")
    parser.add_argument("--warmup", type=int, default=0, help="본 측정 전 미리 호출해 버릴 횟수 (기본 0)")
    parser.add_argument("--timeout", type=float, default=30.0, help="호출당 제한 시간(초, 기본 30)")
    parser.add_argument("--concurrency", "-c", type=int, default=1, help="동시 호출 수 (기본 1)")
    parser.add_argument(
        "--header",
        "-H",
        action="append",
        default=[],
        help="요청 머리글 'Key: Value' (여러 번 지정 가능)",
    )
    parser.add_argument("--method", "-X", default="POST", help="HTTP 메서드 (기본 POST)")
    parser.add_argument("--save", "-s", help="측정 결과를 저장할 JSON 파일 경로")
    parser.add_argument("--log", help="매 호출을 한 줄씩 기록할 JSONL 파일 경로")
    parser.add_argument("--max-p95", type=float, default=None, help="통과 기준 p95 상한(초)")
    parser.add_argument("--max-failures", type=int, default=None, help="통과 기준 허용 실패 수")
    parser.add_argument("--requests-dir", help="요청 JSON 파일 목록을 찾을 폴더 경로")
    parser.add_argument("--demo", action="store_true", help="내장 가짜 지연 서버로 실시간 TUI 스트리밍 시연 (OpenAI 비용 0)")
    parser.add_argument("--plain", action="store_true", help="TUI 없이 텍스트로 출력")
    return parser


def run_plain_cli(args: argparse.Namespace) -> int:
    url = args.url or "http://localhost:5678/webhook/my-helpdesk"
    body_file = args.body_file
    if not body_file and not args.url:
        from tbench.tui import discover_request_files

        for cand in discover_request_files(getattr(args, "requests_dir", None)):
            if cand.name == "faq-vpn.json":
                body_file = str(cand)
                break

    try:
        headers = parse_headers(args.header)
        body_bytes = load_body_bytes(body_file)
    except Exception as exc:
        print(f"오류: {redact_text(str(exc))}", file=sys.stderr)
        return 2

    if args.log:
        Path(args.log).expanduser().unlink(missing_ok=True)

    started_at = dt.datetime.now(dt.timezone.utc).isoformat()

    def _on_record(rec: CallRecord, _all_records: list[CallRecord]) -> None:
        if args.log:
            append_jsonl_log(args.log, rec)
        print(format_plain_row(rec), flush=True)

    records, summary = run_benchmark(
        url,
        n=args.n,
        method=args.method,
        body_bytes=body_bytes,
        headers=headers,
        timeout=args.timeout,
        warmup=args.warmup,
        concurrency=args.concurrency,
        on_record=_on_record,
    )

    if records:
        spark = sparkline([r.seconds for r in records])
        print(spark)
    print(format_summary_line(summary))
    err_line = format_error_breakdown(summary.error_counts)
    if err_line:
        print(f"실패 종류: {err_line}")
    timings_line = format_timings_line(summary.timings_avg)
    if timings_line:
        print(timings_line)

    report = build_report(
        url=url,
        method=args.method,
        body_bytes=body_bytes,
        body_file=body_file,
        n=args.n,
        concurrency=args.concurrency,
        warmup=args.warmup,
        headers=headers,
        started_at=started_at,
        records=records,
        summary=summary,
    )
    if args.save:
        saved = save_report(report, args.save, record_history=True)
        print(f"저장됨: {saved}")

    if args.max_p95 is not None or args.max_failures is not None:
        passed, gate_line = evaluate_gate(
            summary,
            max_p95=args.max_p95,
            max_failures=args.max_failures,
        )
        print(gate_line)
        return 0 if passed else 1

    return 0


def cmd_compare(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="tbench compare", description="두 측정 결과 JSON 비교")
    parser.add_argument("before", help="이전 결과 파일 (a.json)")
    parser.add_argument("after", help="이후 결과 파일 (b.json)")
    args = parser.parse_args(argv)
    try:
        _warnings, table = compare_reports(args.before, args.after)
    except Exception as exc:
        print(f"오류: {redact_text(str(exc))}", file=sys.stderr)
        return 2
    print(table)
    return 0


def cmd_history(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="tbench history", description="저장된 측정 기록 목록 조회")
    parser.add_argument("--limit", "-n", type=int, default=20, help="최대 표시 줄 수")
    args = parser.parse_args(argv)
    items = list_history(limit=args.limit)
    print(format_history_table(items))
    return 0


def cmd_profile(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print("사용법: tbench profile save <이름> <url> [--body-file ...] [-n N] | tbench profile list")
        return 0
    sub = argv[0]
    if sub == "list":
        profiles = load_profiles()
        if not profiles:
            print("저장된 프로필이 없습니다.")
            return 0
        for name, cfg in profiles.items():
            print(f"{name:<15} {cfg.get('url')} (body={cfg.get('body_file')}, n={cfg.get('n', 10)})")
        return 0
    if sub == "save":
        parser = argparse.ArgumentParser(prog="tbench profile save", description="자주 쓰는 벤치마크 설정 저장")
        parser.add_argument("name", help="저장할 프로필 이름")
        parser.add_argument("url", help="호출할 URL")
        parser.add_argument("--body-file", "-b", help="JSON 본문 파일 경로")
        parser.add_argument("-n", "--count", dest="n", type=int, default=10)
        parser.add_argument("--warmup", type=int, default=0)
        parser.add_argument("--timeout", type=float, default=30.0)
        parser.add_argument("--concurrency", "-c", type=int, default=1)
        parser.add_argument("--header", "-H", action="append", default=[])
        parser.add_argument("--method", "-X", default="POST")
        args = parser.parse_args(argv[1:])
        pfile = save_profile(
            args.name,
            url=args.url,
            body_file=args.body_file,
            n=args.n,
            warmup=args.warmup,
            timeout=args.timeout,
            concurrency=args.concurrency,
            method=args.method,
            headers=args.header,
        )
        print(f"프로필 '{args.name}' 저장됨 ({pfile})")
        return 0
    print(f"오류: 알 수 없는 profile 하위 명령 '{sub}'", file=sys.stderr)
    return 2


def cmd_run_profile(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="tbench run", description="저장된 프로필로 벤치마크 실행")
    parser.add_argument("name", help="실행할 프로필 이름")
    parser.add_argument("--body-file", "-b", default=None)
    parser.add_argument("-n", "--count", dest="n", type=int, default=None)
    parser.add_argument("--warmup", type=int, default=None)
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--concurrency", "-c", type=int, default=None)
    parser.add_argument("--header", "-H", action="append", default=None)
    parser.add_argument("--method", "-X", default=None)
    parser.add_argument("--save", "-s", default=None)
    parser.add_argument("--log", default=None)
    parser.add_argument("--max-p95", type=float, default=None)
    parser.add_argument("--max-failures", type=int, default=None)
    parser.add_argument("--requests-dir", default=None)
    parser.add_argument("--plain", action="store_true")
    args = parser.parse_args(argv)

    profiles = load_profiles()
    if args.name not in profiles:
        print(f"오류: 프로필 '{args.name}'을(를) 찾을 수 없습니다.", file=sys.stderr)
        return 2

    prof = profiles[args.name]
    merged = argparse.Namespace(
        url=prof.get("url"),
        body_file=args.body_file if args.body_file is not None else prof.get("body_file"),
        n=args.n if args.n is not None else int(prof.get("n", 10)),
        warmup=args.warmup if args.warmup is not None else int(prof.get("warmup", 0)),
        timeout=args.timeout if args.timeout is not None else float(prof.get("timeout", 30.0)),
        concurrency=args.concurrency if args.concurrency is not None else int(prof.get("concurrency", 1)),
        header=args.header if args.header is not None else list(prof.get("headers") or []),
        method=args.method if args.method is not None else str(prof.get("method", "POST")),
        save=args.save,
        log=args.log,
        max_p95=args.max_p95,
        max_failures=args.max_failures,
        requests_dir=args.requests_dir,
        plain=args.plain,
    )
    return dispatch_benchmark(merged)


def dispatch_benchmark(args: argparse.Namespace) -> int:
    has_gate = args.max_p95 is not None or args.max_failures is not None
    if args.plain or has_gate:
        return run_plain_cli(args)
    try:
        from tbench.tui import run_tui_app
    except ImportError:
        return run_plain_cli(args)
    return run_tui_app(args)


def main(argv: Sequence[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv:
        cmd = raw_argv[0]
        if cmd == "compare":
            return cmd_compare(raw_argv[1:])
        if cmd == "history":
            return cmd_history(raw_argv[1:])
        if cmd == "profile":
            return cmd_profile(raw_argv[1:])
        if cmd == "run":
            return cmd_run_profile(raw_argv[1:])

    parser = build_bench_parser()
    args = parser.parse_args(raw_argv)
    return dispatch_benchmark(args)


if __name__ == "__main__":
    raise SystemExit(main())
