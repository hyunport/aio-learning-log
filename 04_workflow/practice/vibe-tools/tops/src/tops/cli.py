"""Command-line entry point for tops."""

from __future__ import annotations

import argparse
import json
import os
import sys

from tops.client import (
    ReadError,
    UsageError,
    ask,
    audit,
    brief,
    evaluate,
    facts,
    load_eval_cases,
)
from tops.tools import tool_lines
from tops.view import ask_lines, audit_lines, eval_lines, status_lines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tops", description="Read-only n8n operations status")
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status", help="Show current operations status")
    status.add_argument("--n8n", help="n8n base URL (or set TOPS_N8N)")
    status.add_argument("--file", help="Read a saved facts response instead of calling n8n")
    status.add_argument("--from", dest="from_date", help="Start date passed to the facts workflow")
    status.add_argument("--to", dest="to_date", help="End date passed to the facts workflow")
    status.add_argument("--json", action="store_true", help="Print the facts response as JSON")
    question = commands.add_parser("ask", help="Ask a read-only operations question")
    question.add_argument("question", help="Question about operations data")
    question.add_argument("--n8n", help="n8n base URL (or set TOPS_N8N)")
    briefing = commands.add_parser("brief", help="Show the operations briefing")
    briefing.add_argument("--n8n", help="n8n base URL (or set TOPS_N8N)")
    briefing.add_argument("--from", dest="from_date", help="Start date passed to the brief workflow")
    briefing.add_argument("--to", dest="to_date", help="End date passed to the brief workflow")
    ui = commands.add_parser("ui", help="Open the operations dashboard")
    ui.add_argument("--n8n", help="n8n base URL (or set TOPS_N8N)")
    ui.add_argument("--api", help="Data API base URL (or set TOPS_API)")
    ui.add_argument("--file", help="Read a saved facts response instead of calling n8n")
    ui.add_argument("--from", dest="from_date", help="Start date passed to workflows")
    ui.add_argument("--to", dest="to_date", help="End date passed to workflows")
    evaluation = commands.add_parser("eval", help="Evaluate operations answers against cases")
    evaluation.add_argument("file", help="JSON file containing evaluation cases")
    evaluation.add_argument("--n8n", help="n8n base URL (or set TOPS_N8N)")
    evaluation.add_argument("--min-score", type=float, help="Minimum score required by the gate")
    audit_command = commands.add_parser("audit", help="Show past operations questions")
    audit_command.add_argument("--api", help="Data API base URL (or set TOPS_API)")
    tools_command = commands.add_parser("tools", help="Show results from companion tools")
    tools_command.add_argument("--api", help="Data API base URL for tlog (or set TOPS_API)")
    tools_command.add_argument("--from", dest="from_date", default="2026-10-26")
    tools_command.add_argument("--to", dest="to_date", default="2026-10-30")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    n8n = getattr(args, "n8n", None) or os.environ.get("TOPS_N8N")
    api = getattr(args, "api", None) or os.environ.get("TOPS_API")
    if args.command == "ui":
        from tops.app import OpsApp

        app = OpsApp(
            n8n=n8n,
            api=args.api or os.environ.get("TOPS_API"),
            facts_file=args.file,
            from_date=args.from_date,
            to_date=args.to_date,
        )
        app.run()
        return 0
    try:
        if args.command == "status":
            result = facts(n8n, args.file, args.from_date, args.to_date)
        elif args.command == "ask":
            result = ask(n8n, args.question)
        elif args.command == "brief":
            result = brief(n8n, args.from_date, args.to_date)
        elif args.command == "eval":
            cases = load_eval_cases(args.file)
            result = evaluate(n8n, cases, args.min_score)
        elif args.command == "audit":
            result = audit(api)
        else:
            print("\n".join(tool_lines(api, args.from_date, args.to_date)))
            return 0
    except UsageError as error:
        parser.error(str(error))
    except ValueError as error:
        parser.error(str(error))
    except ReadError as error:
        print(f"cannot read: {error}", file=sys.stderr)
        return 1

    if args.command == "status" and args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "status":
        print("\n".join(status_lines(result)))
    elif args.command == "ask":
        print("\n".join(ask_lines(result)))
    elif args.command == "brief":
        sys.stdout.write(result["markdown"])
    elif args.command == "eval":
        print("\n".join(eval_lines(result)))
    else:
        print("\n".join(audit_lines(result)))
    if args.command == "eval" and result.get("gate") == "fail":
        return 4
    return 4 if str(result.get("overall", "")).lower() == "red" else 0


if __name__ == "__main__":
    raise SystemExit(main())
