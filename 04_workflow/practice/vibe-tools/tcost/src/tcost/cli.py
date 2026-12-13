"""CLI entrypoint for tcost."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from tcost import prices as prices_mod
from tcost import tokens as tokens_mod
from tcost import usage as usage_mod
from tcost import workflow as workflow_mod

SUBCOMMANDS = {"count", "usage", "workflow", "compare", "budget", "scan"}


def _format_usd(val: float | None) -> str:
    """Format USD cleanly while preserving up to 8 decimals without trailing zeroes past 4 places."""
    if val is None:
        return "UNKNOWN"
    s = f"{val:.8f}".rstrip("0")
    if "." in s:
        whole, frac = s.split(".", 1)
        if len(frac) < 4:
            frac = frac.ljust(4, "0")
        return f"${whole}.{frac}"
    return f"${val:.4f}"


def _extract_global_flags(argv: list[str]) -> tuple[str | None, bool, float | None, list[str]]:
    """Allow --prices, --json, and --max-usd anywhere in argv."""
    prices_path: str | None = None
    json_flag = False
    max_usd: float | None = None
    remaining: list[str] = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--prices" and i + 1 < len(argv):
            prices_path = argv[i + 1]
            i += 2
        elif arg.startswith("--prices="):
            prices_path = arg.split("=", 1)[1]
            i += 1
        elif arg == "--json":
            json_flag = True
            i += 1
        elif arg == "--max-usd" and i + 1 < len(argv):
            try:
                max_usd = float(argv[i + 1])
            except ValueError:
                raise ValueError(f"Invalid --max-usd value: {argv[i + 1]}")
            i += 2
        elif arg.startswith("--max-usd="):
            val_str = arg.split("=", 1)[1]
            try:
                max_usd = float(val_str)
            except ValueError:
                raise ValueError(f"Invalid --max-usd value: {val_str}")
            i += 1
        else:
            remaining.append(arg)
            i += 1
    return prices_path, json_flag, max_usd, remaining


def _check_max_usd(costs: Sequence[float], max_usd: float | None) -> bool:
    """Return True if any cost exceeds max_usd."""
    if max_usd is None:
        return False
    return any(c > max_usd for c in costs)


def _cmd_count(
    args: argparse.Namespace,
    price_table: dict[str, Any],
    as_json: bool,
    max_usd: float | None,
) -> int:
    warn_msg = prices_mod.warning(price_table)
    target = Path(args.file)
    if not target.exists():
        print(f"Error: file not found: {target}", file=sys.stderr)
        return 2

    out_tokens = args.out
    if out_tokens < 0:
        print("Error: --out must be >= 0", file=sys.stderr)
        return 2

    if target.is_dir():
        return _cmd_scan_or_folder([str(target)], price_table, out_tokens, as_json, max_usd)

    in_tokens = tokens_mod.count_file(target)
    models_filter = args.model if args.model else None
    rows = prices_mod.estimate_all(
        in_tokens=in_tokens,
        out_tokens=out_tokens,
        prices=price_table,
        models_filter=models_filter,
    )

    exceeded = _check_max_usd([r["cost_1_usd"] for r in rows], max_usd)
    payload = {
        "file": target.name,
        "path": str(target),
        "in_tokens": in_tokens,
        "out_tokens": out_tokens,
        "checked": price_table.get("checked"),
        "source": price_table.get("source"),
        "warning": warn_msg,
        "models": rows,
        "max_usd": max_usd,
        "exceeded_max_usd": exceeded,
    }

    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        if warn_msg:
            print(warn_msg)
        checked = price_table.get("checked") or "unverified"
        source = price_table.get("source") or "unknown"
        print(
            f"File: {target.name} · in_tokens={in_tokens} · out_tokens={out_tokens} "
            f"(prices: {checked}, {source})"
        )
        print(f"{'model':<18} {'in_tok':>8} {'out_tok':>8} {'1 call':>14} {'1,000 calls':>14}")
        print("-" * 66)
        for row in rows:
            print(
                f"{row['model']:<18} {row['in_tokens']:>8} {row['out_tokens']:>8} "
                f"{_format_usd(row['cost_1_usd']):>14} {_format_usd(row['cost_1000_usd']):>14}"
            )
        if exceeded:
            print(f"GATE FAILED: cost exceeds --max-usd {max_usd}")

    return 1 if exceeded else 0


def _cmd_usage(
    args: argparse.Namespace,
    price_table: dict[str, Any],
    as_json: bool,
    max_usd: float | None,
) -> int:
    warn_msg = prices_mod.warning(price_table)
    summary = usage_mod.collect_usage(
        paths=args.paths,
        prices=price_table,
        per_day=args.per_day,
        days=args.days,
    )
    exceeded = _check_max_usd([summary["avg_usd"], summary["cost_usd"]], max_usd)
    if warn_msg:
        summary["warning"] = warn_msg

    if as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        if warn_msg:
            print(warn_msg)
        print(
            f"Reports: {summary['reports']} · requests: {summary['requests']} · "
            f"calls: {summary['calls']} · skipped: {summary['skipped']}"
        )
        print(
            f"Tokens: in {summary['prompt_tokens']} / out {summary['completion_tokens']} · "
            f"total: {_format_usd(summary['cost_usd'])} · avg/request: {_format_usd(summary['avg_usd'])}"
        )
        print(
            f"Monthly projection ({summary['per_day']}/day × {summary['days']}d): "
            f"{_format_usd(summary['projected_month_usd'])}"
        )

        if summary["by_model"]:
            print("\n[By Model]")
            for m, row in summary["by_model"].items():
                print(
                    f"  {m:<18} calls={row['calls']:<4} in={row['prompt_tokens']:<6} "
                    f"out={row['completion_tokens']:<6} cost={_format_usd(row['cost_usd'])}"
                )

        if summary["by_user"]:
            print("\n[By User]")
            for u, row in summary["by_user"].items():
                print(
                    f"  {u:<18} req={row['requests']:<4} calls={row['calls']:<4} "
                    f"in={row['prompt_tokens']:<6} out={row['completion_tokens']:<6} "
                    f"cost={_format_usd(row['cost_usd'])}"
                )

        if summary["by_hour"]:
            print("\n[By Hour]")
            bars = summary["hour_bars"]
            for h, row in summary["by_hour"].items():
                bar = bars.get(h, "")
                print(
                    f"  {h:<10} {bar:<8} req={row['requests']:<4} calls={row['calls']:<4} "
                    f"cost={_format_usd(row['cost_usd'])}"
                )
    return 1 if exceeded else 0


def _cmd_workflow(
    args: argparse.Namespace,
    price_table: dict[str, Any],
    as_json: bool,
    max_usd: float | None,
) -> int:
    warn_msg = prices_mod.warning(price_table)
    all_steps: list[dict[str, Any]] = []
    for raw_path in args.files:
        p = Path(raw_path)
        if p.is_dir():
            for child in sorted(p.glob("*.json")):
                if workflow_mod.classify_file(child) == "workflow":
                    all_steps.extend(
                        workflow_mod.inspect_workflow(
                            child,
                            prices=price_table,
                            out_tokens=args.out,
                            strict_models=True,
                        )
                    )
        else:
            all_steps.extend(
                workflow_mod.inspect_workflow(
                    p,
                    prices=price_table,
                    out_tokens=args.out,
                    strict_models=True,
                )
            )

    step_costs = [s["cost_1_usd"] for s in all_steps if s.get("cost_1_usd") is not None]
    exceeded = _check_max_usd(step_costs, max_usd)

    if as_json:
        print(
            json.dumps(
                {
                    "note": "고정 지시문(system prompt)만 계산 (질문·FAQ는 실행 시 추가)",
                    "warning": warn_msg,
                    "steps": all_steps,
                    "exceeded_max_usd": exceeded,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if warn_msg:
            print(warn_msg)
        print("* 고정 지시문(system prompt)만 계산합니다 (질문·FAQ는 실행 시 추가됨).")
        print(
            f"{'workflow · node':<36} {'model':<16} {'tokens':>8} {'max_out':>8} "
            f"{'1 call':>12} {'1,000 calls':>12}"
        )
        print("-" * 98)
        for s in all_steps:
            max_out_str = (
                str(s["max_completion_tokens"])
                if s.get("max_completion_tokens") is not None
                else "-"
            )
            print(
                f"{s['label']:<36} {s['model']:<16} {s['tokens']:>8} {max_out_str:>8} "
                f"{_format_usd(s['cost_1_usd']):>12} {_format_usd(s['cost_1000_usd']):>12}"
            )
    return 1 if exceeded else 0


def _cmd_compare(
    args: argparse.Namespace,
    price_table: dict[str, Any],
    as_json: bool,
    max_usd: float | None,
) -> int:
    warn_msg = prices_mod.warning(price_table)
    file_path = Path(args.file)
    if not file_path.is_file():
        print(f"Error: file not found: {file_path}", file=sys.stderr)
        return 2

    known = list((price_table.get("models") or {}).keys())
    models = args.model if args.model else known[:2]
    if len(models) < 2:
        if len(models) == 1 and len(known) >= 2:
            other = [m for m in known if m != models[0]][0]
            models = [models[0], other]
        else:
            print("Error: need two models to compare (--model A --model B)", file=sys.stderr)
            return 2

    in_tokens = tokens_mod.count_file(file_path)
    comp = workflow_mod.compare_models(
        in_tokens=in_tokens,
        model_a=models[0],
        model_b=models[1],
        out_tokens=args.out,
        prices=price_table,
    )
    comp["file"] = file_path.name
    exceeded = _check_max_usd([comp["cost_a_1_usd"], comp["cost_b_1_usd"]], max_usd)

    if as_json:
        print(json.dumps(comp, ensure_ascii=False, indent=2))
    else:
        if warn_msg:
            print(warn_msg)
        print(
            f"Compare: {file_path.name} · in_tokens={in_tokens} · out_tokens={args.out}"
        )
        print(
            f"  {comp['model_a']:<18} 1 call={_format_usd(comp['cost_a_1_usd'])} · "
            f"1,000 calls={_format_usd(comp['cost_a_1000_usd'])}"
        )
        print(
            f"  {comp['model_b']:<18} 1 call={_format_usd(comp['cost_b_1_usd'])} · "
            f"1,000 calls={_format_usd(comp['cost_b_1000_usd'])}"
        )
        print(f"Result: {comp['summary']} (saving {_format_usd(comp['saving_1000_usd'])} /1,000)")
    return 1 if exceeded else 0


def _cmd_budget(
    args: argparse.Namespace,
    price_table: dict[str, Any],
    as_json: bool,
    max_usd: float | None,
) -> int:
    warn_msg = prices_mod.warning(price_table)
    raw_budget = str(args.usd).lstrip("$")
    try:
        budget_usd = float(raw_budget)
    except ValueError:
        print(f"Error: invalid budget amount: {args.usd}", file=sys.stderr)
        return 2
    if budget_usd < 0:
        print("Error: budget must be >= 0", file=sys.stderr)
        return 2

    file_path = Path(args.file)
    if not file_path.is_file():
        print(f"Error: file not found: {file_path}", file=sys.stderr)
        return 2

    in_tokens = tokens_mod.count_file(file_path)
    rows = workflow_mod.calculate_budget(
        budget_usd=budget_usd,
        in_tokens=in_tokens,
        out_tokens=args.out,
        prices=price_table,
        models_filter=args.model if args.model else None,
    )
    exceeded = _check_max_usd([r["cost_1_usd"] for r in rows], max_usd)

    if as_json:
        print(
            json.dumps(
                {
                    "file": file_path.name,
                    "budget_usd": budget_usd,
                    "in_tokens": in_tokens,
                    "out_tokens": args.out,
                    "models": rows,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if warn_msg:
            print(warn_msg)
        print(
            f"Budget: ${budget_usd:.4f}/day · File: {file_path.name} "
            f"(in={in_tokens}, out={args.out})"
        )
        print(f"{'model':<18} {'1 call cost':>14} {'calls / day':>14}")
        print("-" * 50)
        for r in rows:
            print(
                f"{r['model']:<18} {_format_usd(r['cost_1_usd']):>14} {r['calls_per_day']:>14,}"
            )
    return 1 if exceeded else 0


def _cmd_scan_or_folder(
    paths: Sequence[str],
    price_table: dict[str, Any],
    out_tokens: int,
    as_json: bool,
    max_usd: float | None,
) -> int:
    scan_data = workflow_mod.scan_paths(paths, prices=price_table, out_tokens=out_tokens)
    all_1_costs: list[float] = []
    for item in scan_data["prompt_items"]:
        for mc in item["model_costs"].values():
            all_1_costs.append(mc["cost_1_usd"])
    exceeded = _check_max_usd(all_1_costs, max_usd)

    if as_json:
        print(json.dumps(scan_data, ensure_ascii=False, indent=2))
    else:
        print(
            f"Scanned: {len(scan_data['prompt_files'])} prompt file(s), "
            f"{len(scan_data['workflow_files'])} workflow(s), "
            f"{len(scan_data['report_files'])} report(s), "
            f"skipped {scan_data['skipped_count']} file(s)"
        )
        for sf in scan_data["skipped_files"]:
            print(f"  skipped: {Path(sf).name}")
        for item in scan_data["prompt_items"]:
            print(f"  prompt: {item['label']} ({item['tokens']} tokens)")
    return 1 if exceeded else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tcost",
        description="Estimate LLM token costs before calling OpenAI and summarize test run usage.",
    )
    parser.add_argument("--prices", help="Path to prices.json file")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--max-usd", type=float, default=None, help="Fail with exit code 1 if cost exceeds X")
    subparsers = parser.add_subparsers(dest="command")

    p_count = subparsers.add_parser("count", help="Count tokens and estimate model costs for a file")
    p_count.add_argument("file", help="Path to text/prompt file or folder")
    p_count.add_argument("--out", type=int, default=0, help="Assumed output tokens (default: 0)")
    p_count.add_argument("--model", action="append", help="Filter to specific model(s)")

    p_usage = subparsers.add_parser("usage", help="Aggregate usage.by_step from test run reports")
    p_usage.add_argument("paths", nargs="+", help="Report file(s) or folder(s)")
    p_usage.add_argument("--per-day", type=int, default=None, help="Assumed requests per day")
    p_usage.add_argument("--days", type=int, default=22, help="Working days per month (default: 22)")

    p_wf = subparsers.add_parser("workflow", help="Inspect LLM steps and fixed system prompts in workflow JSON(s)")
    p_wf.add_argument("files", nargs="+", help="Workflow file(s) or folder(s)")
    p_wf.add_argument("--out", type=int, default=0, help="Assumed output tokens (default: 0)")

    p_cmp = subparsers.add_parser("compare", help="Compare two models side-by-side on a prompt file")
    p_cmp.add_argument("file", help="Path to prompt file")
    p_cmp.add_argument("--model", action="append", help="Models to compare (pass twice: --model A --model B)")
    p_cmp.add_argument("--out", type=int, default=0, help="Assumed output tokens (default: 0)")

    p_bud = subparsers.add_parser("budget", help="Calculate daily call capacity for a given USD budget")
    p_bud.add_argument("usd", help="Daily budget in USD (e.g. 1.0 or $1.0)")
    p_bud.add_argument("file", help="Path to prompt file")
    p_bud.add_argument("--out", type=int, default=0, help="Assumed output tokens (default: 0)")
    p_bud.add_argument("--model", action="append", help="Filter to specific model(s)")

    p_scan = subparsers.add_parser("scan", help="Classify files in folder(s) into prompts, workflows, reports, and skipped")
    p_scan.add_argument("paths", nargs="+", help="File(s) or folder(s) to classify")
    p_scan.add_argument("--out", type=int, default=0, help="Assumed output tokens (default: 0)")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(argv if argv is not None else sys.argv[1:])
    try:
        prices_path, as_json, max_usd, cleaned_args = _extract_global_flags(raw_args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    try:
        price_table = prices_mod.load(prices_path)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    # If non-option args are given and the first one is not a subcommand, treat as paths (TUI or --json scan)
    non_flag = [a for a in cleaned_args if not a.startswith("-")]
    if non_flag and non_flag[0] not in SUBCOMMANDS:
        try:
            for p in non_flag:
                if not Path(p).exists():
                    print(f"Error: path not found: {p}", file=sys.stderr)
                    return 2
            if as_json:
                return _cmd_scan_or_folder(non_flag, price_table, 0, True, max_usd)
            from tcost.tui import TcostApp

            app = TcostApp(paths=non_flag, prices_path=prices_path)
            app.run()
            return 0
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    parser = build_parser()
    try:
        args = parser.parse_args(cleaned_args)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    try:
        if args.command == "count":
            return _cmd_count(args, price_table, as_json, max_usd)
        if args.command == "usage":
            return _cmd_usage(args, price_table, as_json, max_usd)
        if args.command == "workflow":
            return _cmd_workflow(args, price_table, as_json, max_usd)
        if args.command == "compare":
            return _cmd_compare(args, price_table, as_json, max_usd)
        if args.command == "budget":
            return _cmd_budget(args, price_table, as_json, max_usd)
        if args.command == "scan":
            return _cmd_scan_or_folder(args.paths, price_table, args.out, as_json, max_usd)
    except prices_mod.UnknownModelError as exc:
        if as_json:
            print(
                json.dumps(
                    {"error": "unknown model", "model": exc.model, "known": exc.known},
                    ensure_ascii=False,
                )
            )
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
