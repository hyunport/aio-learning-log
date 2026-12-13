"""Shared models. Services never store SDK clients or credentials in these objects."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Chunk:
    id: str
    file_path: str
    section: str
    text: str
    chunk_index: int
    vector: list[float] | None = None


@dataclass
class Hit:
    rank: int
    chunk_id: str
    source: str
    section: str
    score: float
    text: str


@dataclass
class SearchResult:
    question: str
    hits: list[Hit] = field(default_factory=list)
    top_score: float = 0.0
    indexed: int = 0


@dataclass
class IndexStats:
    root: str
    db_path: str
    chunking: str | int
    indexed_files: int = 0
    indexed_chunks: int = 0
    changed_files: int = 0
    skipped_files: int = 0
    deleted_files: int = 0
    embedded_chunks: int = 0
    embedding_calls: int = 0


@dataclass
class QAResult:
    question: str
    answer: str
    top_score: float
    hits: list[Hit] = field(default_factory=list)
    cited_sources: list[str] = field(default_factory=list)
    route: str = "자동 답변"


class EmbeddingProvider(Protocol):
    def embed_query(self, text: str) -> list[float]: ...
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


class LLMProvider(Protocol):
    def generate(self, prompt: str, system_message: str = "") -> str: ...
