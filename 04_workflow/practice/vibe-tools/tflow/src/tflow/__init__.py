"""tflow: n8n 워크플로우 JSON 을 트리와 Mermaid 로 보여 주는 도구."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    """CLI 진입점.

    - 기본: 대화형 터미널이면 Textual TUI, 아니면(파이프 등) 텍스트 트리
    - --text: 경고와 텍스트 트리를 출력하고 종료
    - --md: Mermaid 마크다운을 생성하고 텍스트 트리도 출력 (TUI 는 띄우지 않는다)
    - --tui: 비-TTY 에서도 TUI 를 강제
    """
    from tflow.parser import parse_workflow
    from tflow.renderer import render_ascii_tree, write_markdown

    ap = argparse.ArgumentParser(prog="tflow", description="n8n 워크플로우 JSON 을 트리로 보여 줍니다.")
    ap.add_argument("file", help="n8n 워크플로우 JSON 파일 경로")
    ap.add_argument("--md", action="store_true", help="Mermaid 흐름도가 담긴 <파일명>.md 를 생성한다")
    ap.add_argument("--text", action="store_true", help="TUI 대신 텍스트 트리를 출력한다")
    ap.add_argument("--tui", action="store_true", help="비대화형 터미널에서도 TUI 를 실행한다")
    args = ap.parse_args(argv)

    path = Path(args.file)
    try:
        workflow = parse_workflow(path)
    except FileNotFoundError:
        print(f"오류: 파일을 찾을 수 없습니다: {path}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError) as exc:
        print(f"오류: 워크플로우 JSON 을 읽을 수 없습니다: {exc}", file=sys.stderr)
        return 1

    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    use_tui = not args.text and not args.md and (interactive or args.tui)
    if use_tui:
        from tflow.tui import TflowApp

        TflowApp(workflow, path).run()
        return 0

    if workflow.warnings:
        print(f"⚠️ 경고 {len(workflow.warnings)}건")
        for w in workflow.warnings:
            print(f"  - {w}")
        print()

    print(f"{workflow.name}  ({workflow.node_count} nodes, {workflow.edge_count} edges)")
    print(render_ascii_tree(workflow))

    if args.md:
        for target in write_markdown(workflow, path):
            print(f"\n마크다운 생성: {target}")
    return 0
