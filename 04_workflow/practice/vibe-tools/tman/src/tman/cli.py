"""CLI composition and text mode, independent of Textual initialization."""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path
import sys

from .contracts import (
    AppControllerPort, ExplanationsReady, InitialWorkFinished, Notice,
    RecommendationsReady, TldrLoaded, TranslationUpdated,
)
from .controller import TmanController, normalize_input
from .privacy import redact


def build_controller() -> AppControllerPort:
    # W1-owned implementations are imported only when starting a real query.
    from .documents import build_core
    from .parser import render_command
    from .context import ContextReader
    from .enrichment import EnrichmentService
    from .translation_cache import TranslationCache
    from .translator import OpenAITranslator, TranslationService

    core = build_core(cache_root=Path.home() / ".cache/tman")
    translation = enrichment = llm = None
    if os.environ.get("OPENAI_API_KEY"):
        llm = OpenAITranslator()
        translation = TranslationService(llm, TranslationCache(core.store, model=llm.model), owns_translator=True)
        enrichment = EnrichmentService(llm, core.store, render_command)
    controller = TmanController(core=core, translation=translation,
                                context=ContextReader(), enrichment=enrichment)
    if llm is not None:
        llm.limiter = controller.llm_limiter
    return controller


async def run_text(command: str, *, goal: str = "", controller: AppControllerPort) -> int:
    page = None
    patches = {}
    explanation = None
    recommendations = ()
    stream = None
    try:
        begun = controller.begin_query(command, goal, mode="text")
        if begun.error is not None:
            print(redact(begun.error.message), file=sys.stderr)
            return 2 if begun.error.code == "INVALID_COMMAND" else 1
        stream = controller.events(begun.value)
        async for event in stream:
            if event.token != begun.value:
                continue
            if isinstance(event, TldrLoaded):
                if event.result.error is None:
                    page = event.result.value
                else:
                    print(redact(event.result.error.message), file=sys.stderr)
            elif isinstance(event, TranslationUpdated):
                if page is not None and event.update.document_id == page.document_id:
                    for patch in event.update.patches:
                        if patch.error is None and patch.state in ("cached", "translated"):
                            patches[patch.unit_id] = patch.text
            elif isinstance(event, ExplanationsReady):
                if event.result.error is None:
                    explanation = event.result.value
                else:
                    print(redact(event.result.error.message), file=sys.stderr)
            elif isinstance(event, RecommendationsReady):
                if event.result.error is None:
                    recommendations = event.result.value
                else:
                    print(redact(event.result.error.message), file=sys.stderr)
            elif isinstance(event, Notice):
                print(redact(event.issue.message), file=sys.stderr)
            elif isinstance(event, InitialWorkFinished):
                break
        if page is None:
            return 1
        print(f"# {page.name} [{page.source.language}/{page.source.platform}]")
        for unit in page.descriptions:
            print(patches.get(unit.id, unit.source))
        for url in page.more_info_urls:
            print(url)
        notes = {note.example_id: note.text for note in explanation.examples} if explanation else {}
        if explanation:
            print("\n" + explanation.introduction)
        for example in page.examples:
            print("\n" + patches.get(example.description.id, example.description.source))
            print(example.command.copy)
            if example.id in notes:
                print(notes[example.id])
        for item in recommendations:
            print(f"\n{item.title}: {item.description}")
            print(item.command.copy)
        return 0
    finally:
        try:
            closer = getattr(stream, "aclose", None)
            if closer is not None:
                await closer()
        finally:
            await controller.aclose()


async def _run_tui(controller, command, goal) -> int:
    try:
        from .app import TmanApp
        app = TmanApp(controller=controller, initial_command=command, initial_goal=goal)
        await app.run_async()
        return 0
    finally:
        await controller.aclose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tman", description="tldr와 man 명령 도움말",
        epilog="번역·추천: OPENAI_API_KEY. 캐시: ~/.cache/tman/{translations,explanations,recommendations}/")
    parser.add_argument("command", nargs="?", default="", help="조회할 명령 이름")
    parser.add_argument("--text", action="store_true", help="TUI 없이 tldr 출력")
    parser.add_argument("-g", metavar="GOAL", default="", help="상황 추천에 사용할 목표")
    try:
        args = parser.parse_args(argv)
        if args.text and not args.command:
            parser.error("--text에는 COMMAND가 필요합니다")
        if args.command and normalize_input(args.command).error is not None:
            parser.error("안전한 명령 이름만 입력해 주세요")
    except SystemExit as exit:
        return int(exit.code)
    try:
        controller = build_controller()
        if args.text:
            return asyncio.run(run_text(args.command, goal=args.g, controller=controller))
        return asyncio.run(_run_tui(controller, args.command, args.g))
    except KeyboardInterrupt:
        return 130
    except Exception:
        print("tman 서비스를 시작할 수 없습니다. W1/W2 계약 구현과 설치 상태를 확인해 주세요.", file=sys.stderr)
        return 1
