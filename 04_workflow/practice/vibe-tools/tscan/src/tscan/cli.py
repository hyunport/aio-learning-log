"""Command line interface."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .engine import ScanReport, scan_folder
from .git import GitError, install_hook, scan_staged, uninstall_hook


def print_plain(report: ScanReport) -> None:
    for item in report.findings:
        print(f"{item.kind}\t{item.path}:{item.line}\t{item.masked}")
    print(f"scanned={report.scanned} found={len(report.findings)} skipped={report.skipped}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    commands = {"scan", "staged", "install-hook", "uninstall-hook"}
    if not argv or (not argv[0].startswith("-") and argv[0] not in commands):
        from .tui import run_tui
        run_tui(Path(argv[0] if argv else "."))
        return 0
    parser = argparse.ArgumentParser(prog="tscan")
    sub = parser.add_subparsers(dest="command")
    scan = sub.add_parser("scan", help="Scan a folder")
    scan.add_argument("folder", nargs="?", default=".")
    scan.add_argument("--plain", action="store_true", help="Print masked results")
    sub.add_parser("staged", help="Scan staged Git contents")
    sub.add_parser("install-hook", help="Install a pre-commit hook")
    sub.add_parser("uninstall-hook", help="Remove the tscan pre-commit hook")
    args = parser.parse_args(argv)
    if args.command == "scan":
        try:
            report = scan_folder(Path(args.folder))
        except (OSError, ValueError):
            print("tscan: scan failed", file=sys.stderr)
            return 2
        print_plain(report)
        return 1 if report.findings else 0
    if args.command == "staged":
        try:
            report = scan_staged()
        except GitError:
            print("tscan: staged scan failed", file=sys.stderr)
            return 2
        print_plain(report)
        return 1 if report.findings else 0
    if args.command in {"install-hook", "uninstall-hook"}:
        try:
            message = install_hook() if args.command == "install-hook" else uninstall_hook()
        except (GitError, OSError):
            print("tscan: hook operation failed; existing hook was not changed", file=sys.stderr)
            return 2
        print(message)
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
