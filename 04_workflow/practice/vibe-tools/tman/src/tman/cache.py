"""Atomic, user-private JSON storage, document fallback, transactional index pairs."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Iterator

from .contracts import CacheNamespace, Failure, JsonValue, Result, SourceInfo

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "tman"
_NAMESPACES = {"translations", "explanations", "recommendations"}
_MAX_BYTES = 32 * 1024 * 1024


def make_key(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        encoded = part.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.hexdigest()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _encode(value: JsonValue) -> bytes:
    def validate(item):
        if item is None or type(item) in (bool, int, float, str):
            return
        if isinstance(item, list):
            for child in item:
                validate(child)
            return
        if isinstance(item, dict) and all(isinstance(key, str) for key in item):
            for child in item.values():
                validate(child)
            return
        raise TypeError("Not a JSON value")
    validate(value)
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _decode(raw: bytes) -> JsonValue:
    def reject(value: str) -> None:
        raise ValueError("Non-finite JSON")
    return json.loads(raw.decode("utf-8"), parse_constant=reject)


def _invalid() -> Failure:
    return Failure("CACHE_INVALID", "손상된 캐시를 건너뛰었습니다.")


def _io_error() -> Failure:
    return Failure("CACHE_IO", "캐시를 읽거나 저장하지 못했습니다.")


def _timestamp(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("timezone")
    return parsed.astimezone(timezone.utc)


class _Files:
    def __init__(self, root: Path):
        self.root = Path(root).expanduser().absolute()

    def path(self, *parts: str, create: bool = False) -> Path:
        if any(not part or part in {".", ".."} or "/" in part or "\\" in part for part in parts):
            raise OSError("Unsafe cache path")
        if self.root.is_symlink():
            raise OSError("Symlink cache root")
        if create:
            self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.root.chmod(0o700)
        directory = self.root
        for part in parts[:-1]:
            directory = directory / part
            if directory.is_symlink():
                raise OSError("Symlink cache directory")
            if create:
                directory.mkdir(mode=0o700, exist_ok=True)
                directory.chmod(0o700)
        result = directory / parts[-1]
        if result.is_symlink():
            raise OSError("Symlink cache file")
        return result

    @staticmethod
    def read(path: Path) -> bytes | None:
        try:
            descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        except FileNotFoundError:
            return None
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise OSError("Cache is not a regular file")
            raw = stream.read(_MAX_BYTES + 1)
        if len(raw) > _MAX_BYTES:
            raise ValueError("Oversized cache")
        return raw

    @staticmethod
    def write(path: Path, raw: bytes) -> None:
        if len(raw) > _MAX_BYTES:
            raise ValueError("Oversized cache")
        descriptor, temporary = tempfile.mkstemp(prefix=".tman-", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


class JsonDiskStore:
    def __init__(self, root: Path = DEFAULT_CACHE_DIR):
        self.root = Path(root)
        self._files = _Files(self.root)

    async def get(self, namespace: CacheNamespace, key: str) -> Result[JsonValue | None]:
        return await asyncio.to_thread(self._get, namespace, key)

    async def set(self, namespace: CacheNamespace, key: str, value: JsonValue) -> Result[None]:
        return await asyncio.to_thread(self._set, namespace, key, value)

    @staticmethod
    def _safe_key(key: str) -> str:
        return key if re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key) else make_key(key)

    def _get(self, namespace: str, key: str) -> Result[JsonValue | None]:
        if namespace not in _NAMESPACES:
            return Result.failure(_invalid())
        try:
            raw = self._files.read(self._files.path(namespace, self._safe_key(key) + ".json"))
            return Result.success(None if raw is None else _decode(raw))
        except (ValueError, UnicodeError, TypeError, RecursionError):
            return Result.success(None, warnings=(_invalid(),))
        except OSError:
            return Result.failure(_io_error())

    def _set(self, namespace: str, key: str, value: JsonValue) -> Result[None]:
        if namespace not in _NAMESPACES:
            return Result.failure(_invalid())
        try:
            raw = _encode(value)
            self._files.write(self._files.path(namespace, self._safe_key(key) + ".json", create=True), raw)
            return Result.success()
        except (ValueError, TypeError, RecursionError):
            return Result.failure(_invalid())
        except OSError:
            return Result.failure(_io_error())


class DocumentCache:
    """Network/local-error fallback cache; never overrides a successful live result."""
    def __init__(self, root: Path = DEFAULT_CACHE_DIR, *, clock=utc_now):
        self._files, self.clock = _Files(root), clock

    async def get_tldr(self, command: str, source: SourceInfo) -> Result[str | None]:
        return await asyncio.to_thread(self._get, "tldr", command, source.url)

    async def set_tldr(self, command: str, source: SourceInfo, markdown: str) -> Result[None]:
        return await asyncio.to_thread(self._set, "tldr", command, source.url, markdown)

    async def get_man(self, command: str) -> Result[str | None]:
        return await asyncio.to_thread(self._get, "man", command, "local")

    async def set_man(self, command: str, text: str) -> Result[None]:
        return await asyncio.to_thread(self._set, "man", command, "local", text)

    def _get(self, kind: str, command: str, source: str) -> Result[str | None]:
        try:
            path = self._files.path("documents", make_key(kind, command, source) + ".json")
            raw = self._files.read(path)
            if raw is None:
                return Result.success()
            value = _decode(raw)
            if not isinstance(value, dict) or value.get("schema_version") != 1:
                raise ValueError("schema")
            text = value.get("text")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("text")
            if (value.get("kind"), value.get("command"), value.get("source")) != (kind, command, source):
                raise ValueError("identity")
            if value.get("content_hash") != hashlib.sha256(text.encode()).hexdigest():
                raise ValueError("checksum")
            _timestamp(value.get("fetched_at"))
            return Result.success(text)
        except (ValueError, UnicodeError, TypeError, RecursionError):
            return Result.success(None, warnings=(_invalid(),))
        except OSError:
            return Result.failure(_io_error())

    def _set(self, kind: str, command: str, source: str, text: str) -> Result[None]:
        try:
            now = self.clock()
            if now.tzinfo is None or not isinstance(text, str) or not text.strip():
                raise ValueError("document")
            value = {"schema_version": 1, "kind": kind, "command": command, "source": source,
                     "fetched_at": now.astimezone(timezone.utc).isoformat(), "text": text,
                     "content_hash": hashlib.sha256(text.encode()).hexdigest()}
            path = self._files.path("documents", make_key(kind, command, source) + ".json", create=True)
            self._files.write(path, _encode(value))
            return Result.success()
        except (ValueError, TypeError, RecursionError):
            return Result.failure(_invalid())
        except OSError:
            return Result.failure(_io_error())


class IndexCache:
    """Checksummed index/meta pair, flock serialization, last-good crash recovery."""
    def __init__(self, root: Path = DEFAULT_CACHE_DIR):
        self._files = _Files(root)

    @contextmanager
    def _lock(self) -> Iterator[None]:
        path = self._files.path(".index.lock", create=True)
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "a+b") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

    def _pair(self) -> tuple[JsonValue, datetime] | None:
        raw = self._files.read(self._files.path("index.json"))
        meta_raw = self._files.read(self._files.path("index.meta.json"))
        if raw is None and meta_raw is None:
            return None
        if raw is None or meta_raw is None:
            raise ValueError("incomplete pair")
        meta = _decode(meta_raw)
        if not isinstance(meta, dict) or meta.get("schema_version") != 1:
            raise ValueError("schema")
        if meta.get("content_hash") != hashlib.sha256(raw).hexdigest():
            raise ValueError("checksum")
        return _decode(raw), _timestamp(meta.get("fetched_at"))

    def _backup(self) -> tuple[JsonValue, datetime] | None:
        raw = self._files.read(self._files.path(".index.previous.json"))
        if raw is None:
            return None
        value = _decode(raw)
        if not isinstance(value, dict) or value.get("schema_version") != 1 or "payload" not in value:
            raise ValueError("backup")
        payload = value["payload"]
        if value.get("content_hash") != hashlib.sha256(_encode(payload)).hexdigest():
            raise ValueError("backup checksum")
        return payload, _timestamp(value.get("fetched_at"))

    async def load(self) -> Result[tuple[JsonValue, datetime] | None]:
        return await asyncio.to_thread(self._load)

    def _load(self) -> Result[tuple[JsonValue, datetime] | None]:
        try:
            with self._lock():
                try:
                    pair = self._pair()
                    if pair is not None:
                        return Result.success(pair)
                except (ValueError, UnicodeError, TypeError, RecursionError):
                    backup = self._backup()
                    return Result.success(backup, warnings=(_invalid(),))
                return Result.success()
        except (ValueError, UnicodeError, TypeError, RecursionError):
            return Result.success(None, warnings=(_invalid(),))
        except OSError:
            return Result.failure(_io_error())

    async def save(self, payload: JsonValue, fetched_at: datetime, *, source_url: str) -> Result[None]:
        return await asyncio.to_thread(self._save, payload, fetched_at, source_url)

    def _save(self, payload: JsonValue, fetched_at: datetime, source_url: str) -> Result[None]:
        try:
            if fetched_at.tzinfo is None:
                raise ValueError("timezone")
            raw = _encode(payload)
            meta = {"schema_version": 1, "fetched_at": fetched_at.astimezone(timezone.utc).isoformat(),
                    "source_url": source_url, "content_hash": hashlib.sha256(raw).hexdigest()}
            with self._lock():
                try:
                    old = self._pair()
                except (ValueError, UnicodeError, TypeError, RecursionError):
                    old = None
                if old is not None:
                    backup = {"schema_version": 1, "payload": old[0], "fetched_at": old[1].isoformat(),
                              "content_hash": hashlib.sha256(_encode(old[0])).hexdigest()}
                    self._files.write(self._files.path(".index.previous.json", create=True), _encode(backup))
                self._files.write(self._files.path("index.json", create=True), raw)
                self._files.write(self._files.path("index.meta.json", create=True), _encode(meta))
            return Result.success()
        except (ValueError, TypeError, RecursionError):
            return Result.failure(_invalid())
        except OSError:
            return Result.failure(_io_error())
