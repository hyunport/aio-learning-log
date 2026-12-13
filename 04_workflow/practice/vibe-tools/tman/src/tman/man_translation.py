"""Lazy 300/200/40 man scheduling with bounded 20-unit workers."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from .contracts import Failure, ManDocument, TranslationProgress, TranslationUpdate, UnitPatch

INITIAL_TARGETS = 300
ADDITIONAL_TARGETS = 200
PREFETCH_DISTANCE = 40
BATCH_SIZE = 20
WORKERS = 6
_END = object()


class ManSession:
    def __init__(self, document: ManDocument, translate_batch) -> None:
        self.document = document
        self._translate_batch = translate_batch
        self._units = {unit.id: unit for unit in document.translation_units}
        self._states: dict[str, str] = {}
        self._reserved = 0
        self._jobs: asyncio.Queue = asyncio.Queue()
        self._updates: asyncio.Queue = asyncio.Queue()
        self._workers: list[asyncio.Task] = []
        self._started = False
        self._closed = False
        self._last_visible = -1

    @property
    def progress(self) -> TranslationProgress:
        values = tuple(self._states.values())
        return TranslationProgress(
            len(self.document.translation_units), self._reserved, values.count("active"),
            values.count("cached") + values.count("translated"), values.count("failed"))

    def _emit(self, patches: tuple[UnitPatch, ...] = ()) -> None:
        if not self._closed:
            self._updates.put_nowait(TranslationUpdate(self.document.document_id, patches, self.progress))

    def _enqueue(self, units: tuple) -> None:
        # Only queue at most 20 units of one TextKind per job.
        batch = []
        for unit in units:
            if batch and (len(batch) == BATCH_SIZE or batch[-1].kind != unit.kind):
                self._jobs.put_nowait(tuple(batch))
                batch = []
            batch.append(unit)
        if batch:
            self._jobs.put_nowait(tuple(batch))

    def _reserve(self, count: int) -> None:
        start = self._reserved
        self._reserved = min(len(self.document.translation_units), start + count)
        units = self.document.translation_units[start:self._reserved]
        for unit in units:
            self._states[unit.id] = "pending"
        self._enqueue(units)
        self._emit()

    async def updates(self) -> AsyncIterator[TranslationUpdate]:
        if self._started:
            raise RuntimeError("man updates supports one consumer")
        if self._closed:
            return
        self._started = True
        self._reserve(INITIAL_TARGETS)
        self._workers = [asyncio.create_task(self._worker()) for _ in range(WORKERS)]
        if self._last_visible >= 0:
            await self.advance(self._last_visible)
        try:
            while True:
                update = await self._updates.get()
                if update is _END or self._closed:
                    return
                yield update
        finally:
            await self.aclose()

    async def _worker(self) -> None:
        while True:
            units = await self._jobs.get()
            try:
                if self._closed:
                    return
                for unit in units:
                    self._states[unit.id] = "active"
                self._emit()
                try:
                    result = await self._translate_batch(units)
                    if result.error is not None:
                        patches = tuple(UnitPatch(unit.id, "failed", None, result.error) for unit in units)
                    else:
                        patches = result.value
                    expected = {unit.id for unit in units}
                    if (not isinstance(patches, tuple) or len(patches) != len(expected)
                            or {patch.unit_id for patch in patches} != expected
                            or any(patch.state not in {"cached", "translated", "failed"}
                                   or (patch.state == "failed" and (patch.text is not None or patch.error is None))
                                   or (patch.state != "failed" and (not isinstance(patch.text, str)
                                          or not patch.text.strip() or patch.error is not None)) for patch in patches)):
                        raise ValueError
                except asyncio.CancelledError:
                    raise
                except Exception:
                    patches = tuple(UnitPatch(unit.id, "failed", None,
                        Failure("INTERNAL", "문단 번역을 완료할 수 없습니다")) for unit in units)
                if self._closed:
                    return
                for patch in patches:
                    self._states[patch.unit_id] = patch.state
                self._emit(patches)
            finally:
                self._jobs.task_done()

    async def advance(self, last_visible_target: int) -> None:
        if self._closed or type(last_visible_target) is not int:
            return
        total = len(self.document.translation_units)
        visible = max(-1, min(last_visible_target, total - 1))
        self._last_visible = max(self._last_visible, visible)
        if (self._started and visible >= self._reserved - PREFETCH_DISTANCE
                and visible >= 0 and self._reserved < total):
            # This mutation and queue insertion have no await: repeated calls see
            # the new reservation before they can enqueue another copy.
            self._reserve(ADDITIONAL_TARGETS)

    async def retry(self, unit_ids: tuple[str, ...]) -> None:
        if self._closed or not self._started:
            return
        units = []
        for unit_id in dict.fromkeys(unit_ids):
            if self._states.get(unit_id) == "failed":
                self._states[unit_id] = "pending"
                units.append(self._units[unit_id])
        self._enqueue(tuple(units))
        if units:
            self._emit()

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        for task in self._workers:
            task.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        while not self._jobs.empty():
            self._jobs.get_nowait()
            self._jobs.task_done()
        self._updates.put_nowait(_END)
