import asyncio
from datetime import timedelta
import hashlib
import json
import os

import pytest

from tman.cache import DocumentCache, IndexCache, JsonDiskStore, make_key


async def test_json_roundtrip_miss_and_namespaces(tmp_path):
    store = JsonDiskStore(tmp_path / "cache")
    assert (await store.get("translations", "missing")).value is None
    value = {"translation": "압축", "values": [False, 0, None]}
    assert (await store.set("translations", "x", value)).error is None
    assert (await store.get("translations", "x")).value == value
    assert (await store.get("recommendations", "x")).value is None
    assert (await JsonDiskStore(store.root).get("translations", "x")).value == value
    assert os.stat(store.root / "translations" / "x.json").st_mode & 0o777 == 0o600
    assert os.stat(store.root).st_mode & 0o777 == 0o700


async def test_json_corrupt_permissions_and_path_traversal(tmp_path):
    root = tmp_path / "cache"
    store = JsonDiskStore(root)
    await store.set("translations", "key", "value")
    (root / "translations" / "key.json").write_text("{broken")
    result = await store.get("translations", "key")
    assert result.error is None and result.value is None
    assert result.warnings[0].code == "CACHE_INVALID"
    assert (await store.set("../escape", "key", 1)).error.code == "CACHE_INVALID"
    assert (await store.set("translations", "../../escape", "safe")).error is None
    assert not (tmp_path / "escape.json").exists()
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert (await JsonDiskStore(blocker / "sub").set("translations", "x", 1)).error.code == "CACHE_IO"
    assert (await store.set("translations", "nan", float("nan"))).error.code == "CACHE_INVALID"


async def test_symlink_escape_rejected(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "cache"
    root.mkdir()
    (root / "translations").symlink_to(outside, target_is_directory=True)
    result = await JsonDiskStore(root).set("translations", "x", "must not escape")
    assert result.error.code == "CACHE_IO"
    assert not list(outside.iterdir())


async def test_concurrent_atomic_writes(tmp_path):
    store = JsonDiskStore(tmp_path)
    values = [{"n": i, "text": "x" * 1000} for i in range(30)]
    results = await asyncio.gather(*(store.set("translations", "same", value) for value in values))
    assert all(r.error is None for r in results)
    assert (await store.get("translations", "same")).value in values
    assert not list(tmp_path.rglob("*.tmp"))


def test_make_key_unambiguous():
    assert make_key("ab", "c") != make_key("a", "bc")
    assert make_key("가", "b") == make_key("가", "b")
    assert len(make_key("x")) == 64


async def test_document_cache_identity_and_checksum(tmp_path, clock, source):
    cache = DocumentCache(tmp_path, clock=clock)
    assert (await cache.get_tldr("tar", source)).value is None
    assert (await cache.set_tldr("tar", source, "# tar\n> Archive files.")).error is None
    assert (await cache.get_tldr("tar", source)).value.startswith("# tar")
    assert (await cache.get_tldr("other", source)).value is None
    assert (await cache.set_man("tar", "DESCRIPTION\n    Archive files.")).error is None
    assert "Archive files" in (await cache.get_man("tar")).value
    path = next((tmp_path / "documents").glob("*.json"))
    record = json.loads(path.read_text())
    record["text"] = "tampered"
    path.write_text(json.dumps(record))
    loaded = await (cache.get_man("tar") if record["kind"] == "man" else cache.get_tldr("tar", source))
    assert loaded.value is None and loaded.warnings[0].code == "CACHE_INVALID"


async def test_index_pair_backup_and_crash_recovery(tmp_path, clock):
    cache = IndexCache(tmp_path)
    old = {"commands": [{"name": "tar"}]}
    new = {"commands": [{"name": "git"}]}
    assert (await cache.load()).value is None
    assert (await cache.save(old, clock(), source_url="https://example.test/index")).error is None
    assert (await cache.load()).value == (old, clock())
    clock.now += timedelta(days=1)
    assert (await cache.save(new, clock(), source_url="https://example.test/index")).error is None
    (tmp_path / "index.meta.json").write_text("{incomplete")
    recovered = await cache.load()
    assert recovered.value[0] == old
    assert recovered.warnings[0].code == "CACHE_INVALID"


async def test_index_failed_new_pair_retains_last_good(tmp_path, clock, monkeypatch):
    cache = IndexCache(tmp_path)
    old = {"commands": ["tar"]}
    await cache.save(old, clock(), source_url="source")
    original_write = cache._files.write
    def fail_meta(path, raw):
        if path.name == "index.meta.json":
            raise OSError("simulated disk failure")
        original_write(path, raw)
    monkeypatch.setattr(cache._files, "write", fail_meta)
    failed = await cache.save({"commands": ["git"]}, clock(), source_url="source")
    assert failed.error.code == "CACHE_IO"
    assert (await cache.load()).value[0] == old


async def test_invalid_json_types_not_coerced(tmp_path):
    store = JsonDiskStore(tmp_path)
    assert (await store.set("translations", "x", {1: "not a string key"})).error.code == "CACHE_INVALID"
    assert (await store.set("translations", "x", (1, 2))).error.code == "CACHE_INVALID"


async def test_fifo_cache_is_rejected_without_blocking(tmp_path):
    root = tmp_path / "translations"
    root.mkdir()
    os.mkfifo(root / "pipe.json")
    result = await JsonDiskStore(tmp_path).get("translations", "pipe")
    assert result.error.code == "CACHE_IO"
