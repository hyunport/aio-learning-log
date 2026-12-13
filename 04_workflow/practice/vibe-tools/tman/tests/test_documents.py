import asyncio

from conftest import FakeHTTP
from tman.contracts import Failure, HttpResponse, Result
from tman.documents import build_core
from tman.fetcher import BASE_URL


class FakeMan:
    def __init__(self, result):
        self.result, self.calls = result, []

    async def run(self, command, *, timeout):
        self.calls.append((command, timeout))
        return self.result


async def test_build_core_no_construction_io_and_independent_sources(tmp_path, clock, markdown):
    http = FakeHTTP({f"{BASE_URL}/pages.ko/common/tar.md": Result.success(HttpResponse(200, markdown, ()))})
    runner = FakeMan(Result.success("DESCRIPTION\n    Archive files."))
    core = build_core(cache_root=tmp_path / "cache", http=http, man_runner=runner, platform="osx", clock=clock)
    assert not http.calls and not runner.calls and not (tmp_path / "cache").exists()
    page, man = await asyncio.gather(core.documents.fetch_tldr("tar"), core.documents.fetch_man("tar"))
    assert page.value.name == man.value.command == "tar"
    assert len(man.value.translation_units) == 1
    assert (await core.store.set("translations", "x", "번역")).error is None
    await core.aclose()
    await core.aclose()
    assert not http.closed


async def test_man_fallback_but_not_explicit_not_found(tmp_path, clock):
    runner = FakeMan(Result.success("DESCRIPTION\n    Archive files."))
    core = build_core(cache_root=tmp_path, http=FakeHTTP(), man_runner=runner, clock=clock)
    first = await core.documents.fetch_man("tar")
    runner.result = Result.failure(Failure("MAN_UNAVAILABLE", "man 없음"))
    cached = await core.documents.fetch_man("tar")
    assert cached.value == first.value
    assert cached.warnings[0].code == "MAN_UNAVAILABLE"
    runner.result = Result.failure(Failure("NOT_FOUND", "문서 없음"))
    assert (await core.documents.fetch_man("tar")).error.code == "NOT_FOUND"
    await core.aclose()


async def test_internal_http_resource_closed_exactly_once(tmp_path, monkeypatch):
    created = []
    class OwnedHTTP(FakeHTTP):
        def __init__(self):
            super().__init__()
            self.close_calls = 0
            created.append(self)
        async def aclose(self):
            self.close_calls += 1
    monkeypatch.setattr("tman.documents.HttpxGetClient", OwnedHTTP)
    core = build_core(cache_root=tmp_path, man_runner=FakeMan(Result.success("NAME\n    tar")))
    assert not created[0].calls
    await core.aclose()
    await core.aclose()
    assert created[0].close_calls == 1
