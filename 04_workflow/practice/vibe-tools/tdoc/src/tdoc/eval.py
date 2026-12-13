"""Evaluation runner (R5): questions.yaml loader/validator, doc@1 calculation, and report generation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any

import yaml

from .config import InputError, TDocError, canonical_json, get_config, normalize_chunking, validate_question, validate_root
from .indexer import _scan, index_folder
from .schema import SearchResult
from .search import search


@dataclass(frozen=True)
class QuestionSpec:
    question: str
    expected_source: str


@dataclass
class EvalCaseResult:
    question: str
    expected_source: str
    actual_source: str | None
    correct: bool
    score: float = 0.0


@dataclass
class EvalReport:
    root: str
    db_path: str
    chunking: str | int
    provider: str
    model: str
    questions_path: str
    questions_sha256: str
    corpus_sha256: str
    correct: int
    total: int
    doc_at_1: float
    percentage: str
    score_ratio: str
    summary: str
    items: list[EvalCaseResult] = field(default_factory=list)

    @property
    def questions_hash(self) -> str:
        return self.questions_sha256

    @property
    def corpus_hash(self) -> str:
        return self.corpus_sha256

    @property
    def results(self) -> list[EvalCaseResult]:
        return self.items

    @property
    def cases(self) -> list[EvalCaseResult]:
        return self.items

    def format_text(self) -> str:
        return format_report(self)

    def __str__(self) -> str:
        return format_report(self)


def _normalize_rel_source(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError("expected_source must be a non-empty string")
    cleaned = value.strip().replace("\\", "/")
    if cleaned.startswith("/") or ".." in cleaned.split("/"):
        raise InputError(f"expected_source must be a relative path inside root: {value}")
    if not cleaned.endswith(".md"):
        raise InputError(f"expected_source must include .md extension: {value}")
    return cleaned


def load_questions(
    questions_path: str | Path,
    *,
    root: str | Path | None = None,
) -> tuple[list[QuestionSpec], str]:
    """Load and validate questions.yaml, returning (questions, sha256_hex)."""
    path = Path(questions_path).expanduser().resolve()
    if not path.is_file():
        raise InputError("Questions file does not exist")

    try:
        raw_bytes = path.read_bytes()
        text = raw_bytes.decode("utf-8")
        parsed = yaml.safe_load(text)
    except Exception:
        raise InputError("Failed to read or parse questions YAML") from None

    if not isinstance(parsed, dict) or not isinstance(parsed.get("questions"), list) or not parsed["questions"]:
        raise InputError("Questions YAML must contain a non-empty 'questions' list")

    specs: list[QuestionSpec] = []
    for entry in parsed["questions"]:
        if not isinstance(entry, dict):
            raise InputError("Each question entry must be a mapping")
        q_text = validate_question(entry.get("question", ""))
        expected = _normalize_rel_source(entry.get("expected_source", ""))
        specs.append(QuestionSpec(question=q_text, expected_source=expected))

    if root is not None:
        root_path = validate_root(root)
        for spec in specs:
            candidate = (root_path / spec.expected_source).resolve()
            try:
                candidate.relative_to(root_path)
            except ValueError:
                raise InputError(f"Expected source escapes root: {spec.expected_source}") from None
            if not candidate.is_file():
                raise InputError(f"Expected source file is missing in root: {spec.expected_source}")

    questions_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    return specs, questions_sha256


def compute_corpus_sha256(root: str | Path) -> str:
    """Compute deterministic SHA-256 over sorted (source, file_sha256) pairs in root."""
    root_path = validate_root(root)
    files = _scan(root_path)
    pairs = [
        [source, hashlib.sha256(raw).hexdigest()]
        for source, raw in sorted(files.items())
    ]
    return hashlib.sha256(canonical_json(pairs).encode("utf-8")).hexdigest()


def format_report(report: EvalReport) -> str:
    """Format human-readable evaluation report including 'correct / total (XX.X%)'."""
    lines = [
        f"chunking: {report.chunking}",
        f"provider: {report.provider}",
        f"model: {report.model}",
        f"root: {report.root}",
        f"db_path: {report.db_path}",
        f"questions_sha256: {report.questions_sha256}",
        f"corpus_sha256: {report.corpus_sha256}",
        f"doc@1: {report.summary} [{report.score_ratio}]",
    ]
    for idx, item in enumerate(report.items, start=1):
        status = "O" if item.correct else "X"
        actual = item.actual_source if item.actual_source is not None else "(none)"
        lines.append(
            f"{idx:02d}. [{status}] expected={item.expected_source} actual={actual} | {item.question}"
        )
    return "\n".join(lines)


def evaluate(
    questions_path: str | Path,
    *,
    root: str | Path = ".",
    chunking: str | int = "section",
    embedding: Any = None,
    db_dir: str | Path | None = None,
    index_fn: Callable[..., Any] | None = None,
    search_fn: Callable[..., SearchResult] | None = None,
) -> EvalReport:
    """Incrementally index root, evaluate doc@1 (top_k=1, 0 LLM calls), and return EvalReport."""
    root_path = validate_root(root)
    mode = normalize_chunking(chunking)
    specs, questions_sha256 = load_questions(questions_path, root=root_path)

    if embedding is None:
        from .embedding import OpenAIEmbedding

        embedding = OpenAIEmbedding()

    config = get_config(root_path, mode, embedding)
    db_path = str(config.database_path(db_dir))
    corpus_sha256 = compute_corpus_sha256(root_path)

    indexer_runner = index_fn or index_folder
    stats = indexer_runner(root_path, chunking=mode, embedding=embedding, db_dir=db_dir)
    if getattr(stats, "db_path", None):
        db_path = str(stats.db_path)

    search_runner = search_fn or search
    items: list[EvalCaseResult] = []
    for spec in specs:
        res = search_runner(
            spec.question,
            root=root_path,
            chunking=mode,
            top_k=1,
            embedding=embedding,
            db_dir=db_dir,
        )
        if res.hits:
            first = res.hits[0]
            actual_source: str | None = first.source
            hit_score = float(first.score)
        else:
            actual_source = None
            hit_score = 0.0
        is_correct = actual_source is not None and actual_source == spec.expected_source
        items.append(
            EvalCaseResult(
                question=spec.question,
                expected_source=spec.expected_source,
                actual_source=actual_source,
                correct=is_correct,
                score=hit_score,
            )
        )

    total = len(items)
    correct = sum(1 for item in items if item.correct)
    doc_at_1 = correct / total if total > 0 else 0.0
    pct = doc_at_1 * 100.0
    percentage = f"{pct:.1f}%"
    score_ratio = f"{correct}/{total}"
    summary = f"{correct} / {total} ({pct:.1f}%)"

    return EvalReport(
        root=str(root_path),
        db_path=db_path,
        chunking=mode,
        provider=config.provider,
        model=config.model,
        questions_path=str(Path(questions_path).expanduser().resolve()),
        questions_sha256=questions_sha256,
        corpus_sha256=corpus_sha256,
        correct=correct,
        total=total,
        doc_at_1=doc_at_1,
        percentage=percentage,
        score_ratio=score_ratio,
        summary=summary,
        items=items,
    )
