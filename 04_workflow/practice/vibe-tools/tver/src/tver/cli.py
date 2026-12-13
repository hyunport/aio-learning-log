"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import format_change, load, summary
from .store import Store, repo_path
from .operations import compare_with_renames, pull_workflows, restore_version


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    tui_args = raw[:]
    tui_repo = None
    if len(tui_args) >= 2 and tui_args[0] == "--repo":
        tui_repo = tui_args[1]
        tui_args = tui_args[2:]
    if len(tui_args) == 1 and tui_args[0] not in {"diff", "save", "log", "pull", "restore", "--help", "-h"} and not tui_args[0].startswith("-"):
        try:
            file = Path(tui_args[0])
            load(file)
            from .tui import TverApp

            TverApp(file, Store(repo_path(tui_repo))).run()
            return 0
        except (OSError, ValueError, KeyError) as exc:
            print(f"tver: {exc}", file=sys.stderr)
            return 2
    parser = argparse.ArgumentParser(prog="tver", description="Version and compare n8n workflows")
    parser.add_argument("--repo", help="Git store path (default: ~/.tver/store)")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON result")
    sub = parser.add_subparsers(dest="command")
    diff = sub.add_parser("diff", help="compare two workflow files")
    diff.add_argument("old")
    diff.add_argument("new")
    diff.add_argument("name", nargs="?", help="workflow name when comparing revisions")
    save = sub.add_parser("save", help="save a workflow as a version")
    save.add_argument("file")
    log = sub.add_parser("log", help="list saved versions")
    log.add_argument("name")
    pull = sub.add_parser("pull", help="read all workflows from n8n and save versions")
    pull.add_argument("--container", default="day65-n8n-n8n-1")
    restore = sub.add_parser("restore", help="write a saved version to a new file")
    restore.add_argument("rev")
    restore.add_argument("name")
    restore.add_argument("-o", "--output", required=True)
    for command_parser in (diff, save, log, pull, restore):
        command_parser.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(raw)
    try:
        if args.command == "diff":
            if args.name:
                store = Store(repo_path(args.repo))
                old, new = store.get(args.old, args.name), store.get(args.new, args.name)
            else:
                old, new = load(args.old), load(args.new)
            changes = compare_with_renames(old, new)
            if args.json:
                print(json.dumps({"changed": bool(changes), "summary": summary(changes), "changes": [change.json() for change in changes]}, ensure_ascii=False))
            else:
                for change in changes:
                    print(format_change(change))
                print(summary(changes))
            return 1 if changes else 0
        if args.command == "save":
            path = Path(args.file)
            store = Store(repo_path(args.repo))
            if path.is_dir():
                from .extras import workflow_files

                selected, skipped = workflow_files(path)
                results = []
                for file in selected:
                    saved, message = store.save(load(file), file.name)
                    results.append({"file": file.name, "saved": saved, "message": message})
                if args.json:
                    print(json.dumps({"files": results, "skipped": [file.name for file in skipped]}, ensure_ascii=False))
                else:
                    for result in results:
                        print(f"{result['file']}: {result['message']}")
                    for file in skipped:
                        print(f"{file.name}: skipped")
            else:
                saved, message = store.save(load(path), path.name)
                print(json.dumps({"saved": saved, "message": message}, ensure_ascii=False) if args.json else message)
            return 0
        if args.command == "log":
            versions = Store(repo_path(args.repo)).versions(args.name)
            if args.json:
                print(json.dumps([vars(version) for version in versions], ensure_ascii=False))
            else:
                for version in versions:
                    print(f"{version.rev}  {version.date}  {version.message}")
            return 0
        if args.command == "pull":
            saved, total = pull_workflows(Store(repo_path(args.repo)), args.container)
            print(json.dumps({"saved": saved, "total": total}, ensure_ascii=False) if args.json else f"{saved} new version(s) · {total} workflow(s)")
            return 0
        if args.command == "restore":
            target = restore_version(Store(repo_path(args.repo)), args.rev, args.name, args.output)
            print(json.dumps({"restored": str(target)}, ensure_ascii=False) if args.json else f"restored {target}")
            return 0
        parser.print_help()
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False) if args.json else f"tver: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
