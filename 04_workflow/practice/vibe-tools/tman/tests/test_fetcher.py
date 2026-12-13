import asyncio

import httpx
import pytest

from conftest import FakeHTTP
from tman.cache import DocumentCache
from tman.contracts import Failure, HttpResponse, Result, SourceInfo
from tman.fetcher import BASE_URL, HttpxGetClient, TldrFetcher


@pytest.mark.parametrize("platform, expected", [("osx", ["common", "osx", "linux"]), ("linux", ["common", "linux", "osx"])])
async def test_language_and_platform_order(platform, expected):
    http = FakeHTTP()
    result = await TldrFetcher(http=http, platform=platform).fetch_tldr("TAR")
    assert result.error.code == "NOT_FOUND"
    assert [url for url, _ in http.calls] == [f"{BASE_URL}/{lang}/{p}/tar.md" for lang in ("pages.ko", "pages") for p in expected]


async def test_stops_first_valid_korean(markdown):
    url = f"{BASE_URL}/pages.ko/common/tar.md"
    http = FakeHTTP({url: Result.success(HttpResponse(200, markdown, ()))})
    result = await TldrFetcher(http=http, platform="osx").fetch("tar")
    assert result.error is None and result.value.source.language == "ko"
    assert len(http.calls) == 1


async def test_english_fallback_and_invalid_html(markdown):
    html = f"{BASE_URL}/pages.ko/common/tar.md"
    english = f"{BASE_URL}/pages/common/tar.md"
    http = FakeHTTP({html: Result.success(HttpResponse(200, "<html>error</html>", ())),
                     english: Result.success(HttpResponse(200, markdown, ()))})
    result = await TldrFetcher(http=http, platform="osx").fetch_tldr("tar")
    assert result.value.source.language == "en"
    assert len(http.calls) == 4


async def test_network_distinct_from_not_found():
    http = FakeHTTP(default=Result.failure(Failure("TIMEOUT", "시간 초과", True)))
    result = await TldrFetcher(http=http).fetch_tldr("tar")
    assert result.error.code == "TIMEOUT"
    assert len(http.calls) == 6


async def test_bad_input_never_calls_http():
    http = FakeHTTP()
    assert (await TldrFetcher(http=http).fetch_tldr("../tar")).error.code == "INVALID_COMMAND"
    assert http.calls == []


async def test_network_document_cache_fallback(tmp_path, markdown, clock):
    cache = DocumentCache(tmp_path, clock=clock)
    source = SourceInfo("ko", "common", f"{BASE_URL}/pages.ko/common/tar.md")
    await cache.set_tldr("tar", source, markdown)
    http = FakeHTTP(default=Result.failure(Failure("NETWORK", "네트워크 오류", True)))
    result = await TldrFetcher(http=http, cache=cache, platform="osx").fetch_tldr("tar")
    assert result.error is None and result.value.source == source
    assert any(w.code == "NETWORK" for w in result.warnings)
    # Explicit 404 does not resurrect a cached, removed document.
    missing = await TldrFetcher(http=FakeHTTP(), cache=cache).fetch_tldr("tar")
    assert missing.error.code == "NOT_FOUND"


async def test_retry_limits_and_safe_transport_errors():
    calls, sleeps = [], []
    async def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"Retry-After": "999"})
    async def sleep(delay):
        sleeps.append(delay)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        transport = HttpxGetClient(client=client, sleep=sleep)
        result = await transport.get("https://example.test", timeout=5)
        assert result.value.status_code == 429
        assert len(calls) == 3 and sleeps == [30, 30]
        await transport.aclose()
        assert not client.is_closed  # externally supplied resource stays owned by caller
    calls.clear()
    async def broken(request):
        calls.append(request)
        raise httpx.ReadTimeout("sk-private must not escape")
    async with httpx.AsyncClient(transport=httpx.MockTransport(broken)) as client:
        result = await HttpxGetClient(client=client, sleep=sleep).get("https://example.test", timeout=5)
        assert result.error.code == "TIMEOUT" and "sk-private" not in result.error.message
        assert len(calls) == 3


async def test_cancelled_http_propagates():
    async def handler(request):
        raise asyncio.CancelledError()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(asyncio.CancelledError):
            await HttpxGetClient(client=client).get("https://example.test", timeout=5)
