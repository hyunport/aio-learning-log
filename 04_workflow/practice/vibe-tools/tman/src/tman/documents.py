"""Worker 1 composition root implementing DocumentPort and build_core."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Literal

from .cache import DocumentCache, JsonDiskStore, utc_now
from .contracts import CoreServices, Failure, HttpGetPort, ManDocument, ManRunnerPort, Result, TldrPage
from .fetcher import HttpxGetClient, TldrFetcher
from .index import LookupService
from .man import SubprocessManRunner, clean_man_text, parse_man
from .parser import normalize_command


class DocumentService:
    def __init__(self, *, fetcher: TldrFetcher, man_runner: ManRunnerPort,
                 cache: DocumentCache | None = None):
        self.fetcher, self.man_runner, self.cache = fetcher, man_runner, cache

    async def fetch_tldr(self, command: str) -> Result[TldrPage]:
        return await self.fetcher.fetch_tldr(command)

    async def fetch_man(self, command: str) -> Result[ManDocument]:
        normalized = normalize_command(command)
        if normalized.error is not None:
            return Result.failure(normalized.error)
        command = normalized.value or ""
        response = await self.man_runner.run(command, timeout=5.0)
        warnings = list(response.warnings)
        if response.error is not None:
            if self.cache is not None and response.error.code in {"MAN_UNAVAILABLE", "MAN_FAILED", "TIMEOUT"}:
                cached = await self.cache.get_man(command)
                warnings.extend(cached.warnings)
                if cached.error:
                    warnings.append(cached.error)
                if cached.value is not None:
                    parsed = await asyncio.to_thread(parse_man, command, cached.value)
                    if parsed.error is None:
                        return Result.success(parsed.value, warnings=tuple(warnings) + (response.error,))
            return Result.failure(response.error, warnings=tuple(warnings))
        if response.value is None:
            return Result.failure(Failure("INVALID_RESPONSE", "man 문서 내용이 비어 있습니다."))
        cleaned = await asyncio.to_thread(clean_man_text, response.value)
        parsed = await asyncio.to_thread(parse_man, command, cleaned)
        if parsed.error is not None:
            return parsed
        if self.cache is not None:
            stored = await self.cache.set_man(command, cleaned)
            if stored.error:
                warnings.append(stored.error)
        return Result.success(parsed.value, warnings=tuple(warnings))


def build_core(*, cache_root: Path, http: HttpGetPort | None = None,
               man_runner: ManRunnerPort | None = None,
               platform: Literal["osx", "linux"] | None = None,
               clock: Callable[[], datetime] | None = None) -> CoreServices:
    transport = http if http is not None else HttpxGetClient()
    actual_clock = clock if clock is not None else utc_now
    cache = DocumentCache(cache_root, clock=actual_clock)
    fetcher = TldrFetcher(http=transport, platform=platform, cache=cache)
    documents = DocumentService(fetcher=fetcher, man_runner=man_runner if man_runner is not None else SubprocessManRunner(), cache=cache)
    lookup = LookupService(http=transport, cache_root=cache_root, clock=actual_clock)
    store = JsonDiskStore(cache_root)
    closed = False

    async def aclose() -> None:
        nonlocal closed
        if closed:
            return
        closed = True
        if http is None:
            await transport.aclose()  # type: ignore[attr-defined]

    return CoreServices(documents, lookup, store, aclose)
