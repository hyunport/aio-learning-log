from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tman.contracts import *


def command_text(text="tar -tf archive.tar"):
    return CommandText(text, text, text, ())


def page(name="tar", language="en"):
    return TldrPage(name + ":doc", name, SourceInfo(language, "common", "https://example.invalid/page"),
        (TextUnit(name + ":desc", "tldr_description", f"Archive files using `{name}`.", (f"`{name}`",)),),
        ("https://example.invalid/info",),
        (TldrExample(name + ":ex", TextUnit(name + ":title", "tldr_example_title", "List contents.", ()),
                     command_text(f"{name} -tf archive.tar")),), "# " + name)


def man_document(count=450, name="tar"):
    units = tuple(TextUnit(f"{name}:man:{i}", "man_prose", f"Paragraph {i} explains usage.", ()) for i in range(count))
    blocks = tuple(ManBlock(unit.id, "paragraph", "DESCRIPTION", unit.source, "  ", None, unit, i)
                   for i, unit in enumerate(units))
    return ManDocument(name + ":man", name, "\n".join(unit.source for unit in units), blocks, units)


class MemoryStore:
    def __init__(self):
        self.values = {}
        self.fail_get = False
        self.fail_set = False
        self.gets = []
        self.sets = []

    async def get(self, namespace, key):
        self.gets.append((namespace, key))
        if self.fail_get:
            return Result.failure(Failure("CACHE_IO", "캐시 읽기 실패"))
        return Result.success(copy.deepcopy(self.values.get((namespace, key))))

    async def set(self, namespace, key, value):
        self.sets.append((namespace, key, copy.deepcopy(value)))
        if self.fail_set:
            return Result.failure(Failure("CACHE_IO", "캐시 쓰기 실패"))
        self.values[namespace, key] = copy.deepcopy(value)
        return Result.success()


class DiskStoreFake(MemoryStore):
    """Test-only persistent JsonStorePort adapter; production disk I/O is W1's."""
    def __init__(self, root):
        super().__init__()
        self.root = Path(root)

    async def get(self, namespace, key):
        path = self.root / namespace / (key + ".json")
        if not path.exists():
            return Result.success(None)
        return Result.success(json.loads(path.read_text()))

    async def set(self, namespace, key, value):
        path = self.root / namespace / (key + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False))
        return Result.success()


class RecordingTranslator:
    name = "fake:model"
    model = "fake-model"

    def __init__(self):
        self.calls = []
        self.failure = None
        self.mutate = None
        self.active = 0
        self.maximum = 0
        self.gate = None
        self.six_started = asyncio.Event()

    async def translate(self, items, *, kind):
        self.calls.append((kind, items))
        self.active += 1
        self.maximum = max(self.maximum, self.active)
        if self.active >= 6:
            self.six_started.set()
        try:
            if self.gate is not None:
                await self.gate.wait()
            if self.failure is not None:
                return Result.failure(self.failure)
            values = tuple("한국어 " + item for item in items)
            return Result.success(self.mutate(values) if self.mutate else values)
        finally:
            self.active -= 1


class FakeCore:
    def __init__(self):
        self.store = MemoryStore()
        self.fetches = []
        self.suggestion_calls = []
        self.closed = 0
        self.tldr_result = None
        self.man_result = None
        self.tldr_gate = None
        self.man_gate = None
        self.tldr_started = asyncio.Event()
        self.man_started = asyncio.Event()

    def services(self):
        return CoreServices(self, self, self.store, self.aclose)

    async def fetch_tldr(self, command):
        self.fetches.append(("tldr", command))
        self.tldr_started.set()
        if self.tldr_gate:
            await self.tldr_gate.wait()
        return self.tldr_result if self.tldr_result is not None else Result.success(page(command))

    async def fetch_man(self, command):
        self.fetches.append(("man", command))
        self.man_started.set()
        if self.man_gate:
            await self.man_gate.wait()
        return self.man_result if self.man_result is not None else Result.success(man_document(5, command))

    async def complete(self, prefix, *, limit=8):
        return Result.success((Completion(prefix + "r"),))

    async def suggest(self, command, *, limit=5, max_distance=2):
        self.suggestion_calls.append((command, limit, max_distance))
        return Result.success((Suggestion("git", 1),))

    async def aclose(self):
        self.closed += 1


async def collect_initial(controller, token):
    events = []
    stream = controller.events(token)
    try:
        async for event in stream:
            events.append(event)
            if isinstance(event, InitialWorkFinished):
                return events
    finally:
        await stream.aclose()


async def close_iterator(stream):
    await stream.aclose()
