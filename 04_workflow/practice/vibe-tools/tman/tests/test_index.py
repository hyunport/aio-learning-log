import asyncio
from datetime import timedelta
import json

import pytest

from conftest import FakeHTTP
from tman.cache import IndexCache
from tman.contracts import Failure, HttpResponse, Result
from tman.index import INDEX_URL, LookupService, parse_index


@pytest.mark.parametrize("payload, expected", [
    ({"commands": [{"name": "tar", "platform": ["common"]}, {"name": "git"}, {"name": "tar"}]}, ("git", "tar")),
    ({"commands": ["docker", "doc", "../bad"]}, ("doc", "docker")),
])
def test_index_normalization(payload, expected):
    assert parse_index(payload).value == expected


@pytest.mark.parametrize("payload", [None, [], {}, {"commands": []}, {"commands": [None]}, {"commands": [{"bad": 1}]}])
def test_bad_index(payload):
    assert parse_index(payload).error.code == "INVALID_RESPONSE"


async def test_index_ttl_and_concurrent_single_refresh(tmp_path, clock):
    payload = {"commands": [{"name": "docker"}, {"name": "git"}, {"name": "tar"}]}
    http = FakeHTTP({INDEX_URL: Result.success(HttpResponse(200, json.dumps(payload), ()))})
    service = LookupService(http=http, cache_root=tmp_path, clock=clock)
    results = await asyncio.gather(*(service.load_index() for _ in range(12)))
    assert len(http.calls) == 1
    assert all(r.value.commands == ("docker", "git", "tar") for r in results)
    clock.now += timedelta(days=7) - timedelta(microseconds=1)
    assert (await service.load_index()).value.stale is False
    assert len(http.calls) == 1
    clock.now += timedelta(microseconds=1)
    assert (await service.load_index()).error is None
    assert len(http.calls) == 2
    reloaded = LookupService(http=FakeHTTP(), cache_root=tmp_path, clock=clock)
    assert (await reloaded.load_index()).value.commands == ("docker", "git", "tar")
    assert reloaded.http.calls == []


async def test_stale_fallback_and_no_cache(tmp_path, clock):
    cache = IndexCache(tmp_path)
    await cache.save({"commands": ["docker", "git"]}, clock(), source_url=INDEX_URL)
    clock.now += timedelta(days=8)
    failed = FakeHTTP(default=Result.failure(Failure("NETWORK", "오프라인", True)))
    service = LookupService(http=failed, cache_root=tmp_path, clock=clock)
    loaded = await service.load_index()
    assert loaded.error is None and loaded.value.stale is True
    assert any(w.code == "NETWORK" for w in loaded.warnings)
    assert [c.command for c in (await service.complete("doc")).value] == ["docker"]
    empty = LookupService(http=failed, cache_root=tmp_path / "empty", clock=clock)
    assert (await empty.complete("doc")).value == ()
    assert (await empty.suggest("gti")).value == ()


async def test_invalid_update_does_not_overwrite_good_index(tmp_path, clock):
    cache = IndexCache(tmp_path)
    await cache.save({"commands": ["git"]}, clock(), source_url=INDEX_URL)
    before = (tmp_path / "index.json").read_bytes()
    clock.now += timedelta(days=8)
    http = FakeHTTP(default=Result.success(HttpResponse(200, '{"error":"bad response"}', ())))
    service = LookupService(http=http, cache_root=tmp_path, clock=clock)
    assert (await service.load_index()).value.commands == ("git",)
    assert (tmp_path / "index.json").read_bytes() == before


async def test_lookup_suggestions_and_empty_prefix(tmp_path, clock):
    http = FakeHTTP(default=Result.success(HttpResponse(200, '{"commands":["git","gtr","docker"]}', ())))
    service = LookupService(http=http, cache_root=tmp_path, clock=clock)
    assert (await service.complete("")).value == () and not http.calls
    assert (await service.suggest("gti")).value[0].command == "git"
    assert (await service.suggest("../x")).error.code == "INVALID_COMMAND"


async def test_offline_refresh_cooldown_then_recovers(tmp_path, clock):
    http = FakeHTTP(default=Result.failure(Failure("NETWORK", "오프라인", True)))
    service = LookupService(http=http, cache_root=tmp_path, clock=clock)
    await asyncio.gather(*(service.complete("doc") for _ in range(20)))
    assert len(http.calls) == 1
    http.default = Result.success(HttpResponse(200, '{"commands":["docker"]}', ()))
    clock.now += timedelta(seconds=60)
    assert [v.command for v in (await service.complete("doc")).value] == ["docker"]
    assert len(http.calls) == 2
