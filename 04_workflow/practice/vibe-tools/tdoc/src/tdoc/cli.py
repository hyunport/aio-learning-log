"""CLI routing; optional QA/TUI modules are imported only on their own path."""
import argparse
from dataclasses import asdict
import json
import sys
from .config import InputError, TDocError, normalize_chunking, validate_min_score, validate_root
from .embedding import FakeEmbedding, OpenAIEmbedding
from .indexer import index_folder
from .search import search


def _chunking(value):
    try:
        return normalize_chunking(value)
    except InputError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


def _positive(value):
    try:
        number = int(value)
        if number <= 0:
            raise ValueError
        return number
    except ValueError:
        raise argparse.ArgumentTypeError("must be a positive integer") from None


def _score(value):
    try:
        return validate_min_score(float(value))
    except (ValueError, InputError):
        raise argparse.ArgumentTypeError("must be a finite score between -1 and 1") from None


def _options(parser):
    parser.add_argument("--chunking", type=_chunking, default="section")
    parser.add_argument("--provider", choices=["openai", "fake"], default="openai")
    parser.add_argument("--db-dir", default=None, help="override SQLite directory")


def _escape(value):
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def launch_tui(root, **kwargs):
    try:
        from .tui import TDocApp
    except ImportError:
        raise InputError("TUI module is not available yet") from None
    TDocApp(root, **kwargs).run()


def _llm(provider):
    try:
        from .llm import FakeLLM, OpenAILLM
    except ImportError:
        raise InputError("LLM module is not available yet") from None
    return FakeLLM() if provider == "fake" else OpenAILLM()


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="tdoc", description="Local Markdown indexing and retrieval")
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index", help="incrementally index a Markdown folder")
    index.add_argument("folder")
    _options(index)
    for command in ("search", "ask"):
        child = commands.add_parser(command)
        child.add_argument("question")
        child.add_argument("--root", default=".")
        child.add_argument("--top-k", type=_positive, default=3)
        if command == "ask":
            child.add_argument("--min-score", type=_score, default=0.33)
        _options(child)
    evaluate = commands.add_parser("eval")
    evaluate.add_argument("questions_path")
    evaluate.add_argument("--root", default=".")
    _options(evaluate)
    tui = commands.add_parser("tui", help="open a folder in Textual (or tdoc <folder>)")
    tui.add_argument("folder")
    tui.add_argument("--top-k", type=_positive, default=3)
    tui.add_argument("--min-score", type=_score, default=0.33)
    _options(tui)
    if args and not args[0].startswith("-") and args[0] not in {"index", "search", "ask", "eval", "tui"}:
        args.insert(0, "tui")
    options = parser.parse_args(args)
    try:
        embedding = FakeEmbedding() if options.provider == "fake" else OpenAIEmbedding()
        shared = dict(chunking=options.chunking, embedding=embedding, db_dir=options.db_dir)
        if options.command == "index":
            print(json.dumps(asdict(index_folder(options.folder, **shared)), ensure_ascii=False))
        elif options.command == "search":
            result = search(options.question, root=options.root, top_k=options.top_k, **shared)
            for hit in result.hits:
                print(f"{hit.rank}\t{hit.score:.4f}\t{_escape(hit.source)}\t{_escape(hit.section)}")
        elif options.command == "tui":
            root = validate_root(options.folder)
            launch_tui(root, top_k=options.top_k, min_score=options.min_score,
                       llm=_llm(options.provider), **shared)
        elif options.command == "ask":
            from .qa import answer_question
            result = answer_question(options.question, root=options.root, top_k=options.top_k,
                                     min_score=options.min_score, llm=_llm(options.provider), **shared)
            print(result.answer)
            for hit in result.hits:
                print(f"[{hit.rank}]\t{hit.score:.4f}\t{_escape(hit.source)}\t{_escape(hit.section)}")
        else:
            from .eval import evaluate as run_evaluation
            result = run_evaluation(options.questions_path, root=options.root, **shared)
            print(json.dumps(asdict(result), ensure_ascii=False))
        return 0
    except InputError as exc:
        print(f"tdoc: {exc}", file=sys.stderr)
        return 2
    except TDocError as exc:
        print(f"tdoc: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("tdoc: operation failed; check the selected module and storage", file=sys.stderr)
        return 1
