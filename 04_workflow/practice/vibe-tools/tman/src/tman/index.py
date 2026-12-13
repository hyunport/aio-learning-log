"""Validated tldr index, seven-day cache and nonblocking local lookup."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import json
from pathlib import Path

from .cache import DEFAULT_CACHE_DIR, IndexCache, utc_now
from .contracts import CommandIndex, Completion, Failure, HttpGetPort, JsonValue, Result, Suggestion
from .fetcher import HttpxGetClient, http_failure
from .parser import normalize_command
from .suggest import complete, suggest

INDEX_URL = "https://github.com/tldr-pages/tldr/releases/latest/download/index.json"
INDEX_TTL = timedelta(days=7)


def parse_index(payload: JsonValue) -> Result[tuple[str, ...]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("commands"), list):
        return Result.failure(Failure("INVALID_RESPONSE", "명령 인덱스 형식이 올바르지 않습니다."))
    names: set[str] = set()
    for item in payload["commands"]:
        name = item.get("name") if isinstance(item, dict) else item
        if not isinstance(name, str):
            return Result.failure(Failure("INVALID_RESPONSE", "명령 인덱스 항목이 올바르지 않습니다."))
        normalized = normalize_command(name)
        if normalized.error is None and normalized.value:
            names.add(normalized.value)
    if not names:
        return Result.failure(Failure("INVALID_RESPONSE", "사용할 수 있는 명령 인덱스가 없습니다."))
    return Result.success(tuple(sorted(names)))


class LookupService:
    def __init__(self, *, http: HttpGetPort | None = None, cache_root: Path = DEFAULT_CACHE_DIR,
                 cache: IndexCache | None = None, clock=utc_now):
        self.http = http if http is not None else HttpxGetClient()
        self._owns_http = http is None
        self.cache = cache if cache is not None else IndexCache(cache_root)
        self.clock = clock
        self._lock = asyncio.Lock()
        self._snapshot: CommandIndex | None = None
        self._retry_at = None
        self._last_failure: Failure | None = None

    def _fresh(self, index: CommandIndex) -> bool:
        elapsed = self.clock() - index.fetched_at
        return timedelta(0) <= elapsed < INDEX_TTL

    async def load_index(self) -> Result[CommandIndex]:
        async with self._lock:
            if self._snapshot is not None and self._fresh(self._snapshot):
                return Result.success(self._snapshot)
            # A disconnected network must not be retried on every keystroke.
            if self._retry_at is not None and self.clock() < self._retry_at:
                if self._snapshot is not None:
                    return Result.success(self._snapshot, warnings=(self._last_failure,) if self._last_failure else ())
                return Result.failure(self._last_failure or Failure("NETWORK", "명령 인덱스를 불러오지 못했습니다.", True))
            warnings: list[Failure] = []
            snapshot = self._snapshot
            saved = await self.cache.load()
            warnings.extend(saved.warnings)
            if saved.error:
                warnings.append(saved.error)
            if saved.value is not None:
                payload, fetched_at = saved.value
                parsed = await asyncio.to_thread(parse_index, payload)
                if parsed.error is None and parsed.value is not None:
                    snapshot = CommandIndex(parsed.value, fetched_at, False)
                else:
                    warnings.append(Failure("CACHE_INVALID", "손상된 명령 인덱스를 건너뛰었습니다."))
            if snapshot is not None and self._fresh(snapshot):
                self._snapshot = CommandIndex(snapshot.commands, snapshot.fetched_at, False)
                return Result.success(self._snapshot, warnings=tuple(warnings))
            response = await self.http.get(INDEX_URL, timeout=10.0)
            issue = response.error
            payload = None
            if issue is None and response.value is not None:
                if response.value.status_code == 200:
                    try:
                        payload = await asyncio.to_thread(json.loads, response.value.text)
                    except (ValueError, TypeError, RecursionError):
                        issue = Failure("INVALID_RESPONSE", "명령 인덱스 JSON이 올바르지 않습니다.")
                else:
                    issue = http_failure(response.value.status_code)
            if issue is None:
                parsed = await asyncio.to_thread(parse_index, payload)
                issue = parsed.error
                if issue is None and parsed.value is not None:
                    now = self.clock()
                    self._snapshot = CommandIndex(parsed.value, now, False)
                    self._retry_at = self._last_failure = None
                    stored = await self.cache.save(payload, now, source_url=INDEX_URL)
                    if stored.error:
                        warnings.append(stored.error)
                    return Result.success(self._snapshot, warnings=tuple(warnings))
            issue = issue or Failure("INVALID_RESPONSE", "명령 인덱스 응답이 비어 있습니다.")
            self._last_failure = issue
            self._retry_at = self.clock() + timedelta(seconds=60)
            if snapshot is not None:
                self._snapshot = CommandIndex(snapshot.commands, snapshot.fetched_at, True)
                return Result.success(self._snapshot, warnings=tuple(warnings) + (issue,))
            return Result.failure(issue, warnings=tuple(warnings))

    async def complete(self, prefix: str, *, limit: int = 8) -> Result[tuple[Completion, ...]]:
        if not prefix.strip():
            return Result.success(())
        loaded = await self.load_index()
        if loaded.error is not None or loaded.value is None:
            issues = loaded.warnings + ((loaded.error,) if loaded.error else ())
            return Result.success((), warnings=issues)
        values = await asyncio.to_thread(complete, prefix, loaded.value.commands, limit=limit)
        return Result.success(values, warnings=loaded.warnings)

    async def suggest(self, command: str, *, limit: int = 5, max_distance: int = 2) -> Result[tuple[Suggestion, ...]]:
        normalized = normalize_command(command)
        if normalized.error is not None:
            return Result.failure(normalized.error)
        loaded = await self.load_index()
        if loaded.error is not None or loaded.value is None:
            issues = loaded.warnings + ((loaded.error,) if loaded.error else ())
            return Result.success((), warnings=issues)
        values = await asyncio.to_thread(suggest, normalized.value or "", loaded.value.commands,
                                         limit=limit, max_distance=max_distance)
        return Result.success(values, warnings=loaded.warnings)

    async def aclose(self) -> None:
        if self._owns_http:
            await self.http.aclose()  # type: ignore[attr-defined]
