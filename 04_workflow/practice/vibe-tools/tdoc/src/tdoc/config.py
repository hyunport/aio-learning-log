"""Canonical configuration and deterministic, isolated SQLite paths."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

DEFAULT_DB_DIR = Path(__file__).resolve().parents[2] / ".tdoc"
SCHEMA_VERSION = 1
SPLITTER_VERSION = 1


class TDocError(Exception):
    """An operation failed; messages must not contain provider exception text."""


class InputError(TDocError, ValueError):
    """Invalid user input or missing configuration (CLI exit 2)."""


def normalize_chunking(value: str | int) -> str | int:
    if value == "section":
        return "section"
    if isinstance(value, bool):
        raise InputError("chunking must be 'section' or a positive integer")
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and int(value) > 0:
        return int(value)
    raise InputError("chunking must be 'section' or a positive integer")


def validate_root(root) -> Path:
    path = Path(root).expanduser().resolve()
    if not path.is_dir():
        raise InputError("Document folder does not exist or is not a directory")
    return path


def validate_question(question: str) -> str:
    if not isinstance(question, str) or not question.strip():
        raise InputError("question is required")
    return question.strip()


def validate_top_k(top_k: int) -> int:
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise InputError("top_k must be a positive integer")
    return top_k


def validate_min_score(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not -1 <= value <= 1:
        raise InputError("min_score must be a finite number between -1 and 1")
    return float(value)


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class IndexConfig:
    root: Path
    chunking: str | int
    provider: str
    model: str
    dimensions: int | None

    @property
    def metadata(self) -> dict:
        return {"root": str(self.root), "chunking": self.chunking,
                "provider": self.provider, "model": self.model,
                "dimensions": self.dimensions, "schema_version": SCHEMA_VERSION,
                "splitter_version": SPLITTER_VERSION}

    def database_path(self, db_dir=None) -> Path:
        root_id = hashlib.sha256(str(self.root).encode()).hexdigest()
        settings = {k: v for k, v in self.metadata.items() if k != "root"}
        config_id = hashlib.sha256(canonical_json(settings).encode()).hexdigest()
        return Path(db_dir if db_dir is not None else DEFAULT_DB_DIR).expanduser().resolve() / f"{root_id}-{config_id}.sqlite"


def get_config(root, chunking, embedding) -> IndexConfig:
    dimensions = getattr(embedding, "dimensions", None)
    if dimensions is not None and (isinstance(dimensions, bool) or not isinstance(dimensions, int) or dimensions <= 0):
        raise InputError("Embedding dimensions must be a positive integer")
    provider = getattr(embedding, "provider_name", type(embedding).__module__ + "." + type(embedding).__qualname__)
    return IndexConfig(validate_root(root), normalize_chunking(chunking), provider,
                       getattr(embedding, "model", "custom"), dimensions)


def database_path(root, *, chunking="section", embedding, db_dir=None) -> Path:
    return get_config(root, chunking, embedding).database_path(db_dir)
