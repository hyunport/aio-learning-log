"""명령줄 진입점: tcrew "<질문>" [--plain]"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .display import format_step_title
from .llm import FakeProvider, LLMProvider, OpenAIProvider
from .models import StepResult
from .pipeline import CrewConfigError, CrewPipeline, load_crew_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tcrew", description="역할이 차례로 일하는 LLM 협업 도구")
    parser.add_argument("question", nargs="?", help="역할들에게 맡길 질문 (TUI에서는 주면 바로 실행, 생략하면 입력창에서 받음)")
    parser.add_argument("--plain", action="store_true", help="TUI 없이 각 역할의 결과를 순서대로 출력 (질문 필요)")
    parser.add_argument("--config", default="crew.yaml", help="역할 설정 파일 (기본: crew.yaml)")
    parser.add_argument(
        "--provider",
        choices=["openai", "fake"],
        default="openai",
        help="LLM 제공자 (fake는 비용 없는 점검용, 기본: openai)",
    )
    parser.add_argument("--runs-dir", default="runs", help="실행 기록(JSON)을 저장할 폴더 (기본: runs)")
    return parser


def _print_step(step: StepResult) -> None:
    print(f"=== {format_step_title(step)} ===")
    print(step.output)
    print(flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.plain and not args.question:
        print('--plain에는 질문이 필요합니다. 예: tcrew "VPN 인증서 교체 공지를 써 줘" --plain', file=sys.stderr)
        return 2

    try:
        config = load_crew_config(args.config)
    except CrewConfigError as e:
        print(f"설정 오류: {e}", file=sys.stderr)
        return 2

    provider: LLMProvider = FakeProvider() if args.provider == "fake" else OpenAIProvider(model=config.model)

    if not args.plain:
        from .ui import CrewApp  # Textual은 TUI를 열 때만 불러온다

        app = CrewApp(config, provider, question=args.question, runs_dir=args.runs_dir)
        app.run()
        for path in app.log_paths:
            print(f"기록: {path}")
        return 0

    result = CrewPipeline(config, provider, on_step_complete=_print_step, runs_dir=args.runs_dir).run(args.question)
    if result.halted:
        print("검토를 통과하지 못해 멈췄습니다. 이후 역할은 실행하지 않았습니다 (사람이 확인하세요).", file=sys.stderr)
    if result.log_path:
        print(f"기록: {result.log_path}")
    if result.log_error:
        print(f"경고: 실행 기록을 저장하지 못했습니다 ({result.log_error})", file=sys.stderr)
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
