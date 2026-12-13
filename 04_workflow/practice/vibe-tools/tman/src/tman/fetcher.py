"""Injectable async HTTP transport and Korean-first tldr page discovery."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import sys

import httpx

from .cache import DocumentCache
from .contracts import Failure, HttpGetPort, HttpResponse, Result, SourceInfo, TldrPage
from .parser import normalize_command, parse_tldr

BASE_URL = "https://raw.githubusercontent.com/tldr-pages/tldr/main"


def http_failure(status: int) -> Failure:
    if status == 404:
        return Failure("NOT_FOUND", "요청한 문서가 없습니다.")
    if status in (401, 403):
        return Failure("AUTH", "문서 서버에 접근할 수 없습니다.")
    if status == 429:
        return Failure("RATE_LIMIT", "문서 요청이 제한되었습니다. 잠시 후 다시 시도해 주세요.", True)
    if status >= 500:
        return Failure("REMOTE_SERVER", "문서 서버에 일시적인 문제가 있습니다.", True)
    return Failure("INVALID_RESPONSE", "문서 서버의 응답이 올바르지 않습니다.")


class HttpxGetClient:
    """No I/O on construction; bounded retries, cancellation and safe errors."""
    def __init__(self, *, client: httpx.AsyncClient | None = None, sleep=asyncio.sleep):
        self._client, self._owned, self._sleep = client, client is None, sleep
        self._closed = False

    async def get(self, url: str, *, timeout: float) -> Result[HttpResponse]:
        if self._closed:
            return Result.failure(Failure("NETWORK", "문서 연결이 종료되었습니다."))
        if self._client is None:
            self._client = httpx.AsyncClient(follow_redirects=True)
        for attempt in range(3):
            delay = min(2 ** attempt, 30)
            try:
                response = await self._client.get(url, timeout=timeout)
                if (response.status_code != 429 and response.status_code < 500) or attempt == 2:
                    if len(response.content) > 32 * 1024 * 1024:
                        return Result.failure(Failure("INVALID_RESPONSE", "문서 응답이 너무 큽니다."))
                    return Result.success(HttpResponse(response.status_code, response.text, tuple(response.headers.items())))
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    try:
                        delay = min(30.0, max(0.0, float(retry_after)))
                    except ValueError:
                        try:
                            delay = min(30.0, max(0.0, (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds()))
                        except (ValueError, TypeError, OverflowError):
                            pass
            except httpx.TimeoutException:
                if attempt == 2:
                    return Result.failure(Failure("TIMEOUT", "문서 요청 시간이 초과되었습니다.", True))
            except httpx.RequestError:
                if attempt == 2:
                    return Result.failure(Failure("NETWORK", "문서 서버에 연결하지 못했습니다.", True))
            except (ValueError, UnicodeError):
                return Result.failure(Failure("INVALID_RESPONSE", "문서 응답을 읽지 못했습니다."))
            await self._sleep(delay)
        return Result.failure(Failure("INTERNAL", "문서를 불러오지 못했습니다."))

    async def aclose(self) -> None:
        self._closed = True
        if self._owned and self._client is not None:
            await self._client.aclose()


class TldrFetcher:
    def __init__(self, *, http: HttpGetPort | None = None, platform: str | None = None,
                 cache: DocumentCache | None = None, timeout: float = 5.0):
        self.http = http if http is not None else HttpxGetClient()
        self._owns_http = http is None
        self.platform = platform or ("osx" if sys.platform == "darwin" else "linux")
        if self.platform not in {"osx", "linux"}:
            raise ValueError("platform must be osx or linux")
        self.cache, self.timeout = cache, timeout

    async def fetch_tldr(self, command: str) -> Result[TldrPage]:
        normalized = normalize_command(command)
        if normalized.error is not None:
            return Result.failure(normalized.error)
        command = normalized.value or ""
        other = "linux" if self.platform == "osx" else "osx"
        first_error: Failure | None = None
        warnings: list[Failure] = []
        fallback: TldrPage | None = None
        for language in ("ko", "en"):
            directory = "pages.ko" if language == "ko" else "pages"
            for platform in ("common", self.platform, other):
                url = f"{BASE_URL}/{directory}/{platform}/{command}.md"
                source = SourceInfo(language, platform, url)  # type: ignore[arg-type]
                response = await self.http.get(url, timeout=self.timeout)
                issue = response.error
                if issue is None:
                    if response.value is None:
                        issue = Failure("INVALID_RESPONSE", "문서 서버의 응답이 비어 있습니다.")
                    elif response.value.status_code == 200:
                        parsed = await asyncio.to_thread(parse_tldr, response.value.text, source=source)
                        if parsed.error is None and parsed.value is not None and parsed.value.name == command:
                            if self.cache is not None:
                                stored = await self.cache.set_tldr(command, source, response.value.text)
                                if stored.error:
                                    warnings.append(stored.error)
                            return Result.success(parsed.value, warnings=tuple(warnings))
                        issue = parsed.error or Failure("INVALID_RESPONSE", "문서 이름이 요청과 일치하지 않습니다.")
                    else:
                        issue = http_failure(response.value.status_code)
                if issue.code == "NOT_FOUND":
                    continue
                first_error = first_error or issue
                if self.cache is not None and issue.code in {"NETWORK", "TIMEOUT", "REMOTE_SERVER", "RATE_LIMIT"}:
                    cached = await self.cache.get_tldr(command, source)
                    warnings.extend(cached.warnings)
                    if cached.error:
                        warnings.append(cached.error)
                    if fallback is None and cached.value is not None:
                        parsed = await asyncio.to_thread(parse_tldr, cached.value, source=source)
                        if parsed.error is None and parsed.value is not None and parsed.value.name == command:
                            fallback = parsed.value
        if fallback is not None:
            warning = Failure("NETWORK", "네트워크 조회에 실패해 저장된 문서를 표시합니다.", True)
            return Result.success(fallback, warnings=tuple(warnings) + (warning,))
        if first_error is not None:
            return Result.failure(first_error, warnings=tuple(warnings))
        return Result.failure(Failure("NOT_FOUND", f"tldr에 '{command}' 페이지가 없어요."))

    async def fetch(self, command: str) -> Result[TldrPage]:
        return await self.fetch_tldr(command)

    async def aclose(self) -> None:
        if self._owns_http:
            await self.http.aclose()  # type: ignore[attr-defined]
