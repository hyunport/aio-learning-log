"""Local token counting using tiktoken (o200k_base) without calling OpenAI."""

from __future__ import annotations

from pathlib import Path
import tiktoken

_ENCODING = None


def _get_encoding() -> tiktoken.Encoding:
    global _ENCODING
    if _ENCODING is None:
        _ENCODING = tiktoken.get_encoding("o200k_base")
    return _ENCODING


def count(text: str) -> int:
    """Count tokens in text locally using tiktoken o200k_base."""
    if not text:
        return 0
    enc = _get_encoding()
    return len(enc.encode(text))


def count_file(path: str | Path) -> int:
    """Read a text file and return its token count."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    text = file_path.read_text(encoding="utf-8")
    return count(text)
