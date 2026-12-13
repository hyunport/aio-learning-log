import asyncio
import unittest

from support import *
from tman.man_translation import ManSession
from tman.translator import TranslationService


class ManSessionTests(unittest.IsolatedAsyncioTestCase):
    async def read_until(self, stream, predicate):
        while True:
            update = await asyncio.wait_for(anext(stream), 2)
            p = update.progress
            self.assertLessEqual(0, p.successful + p.failed)
            self.assertLessEqual(p.successful + p.failed, p.reserved)
            self.assertLessEqual(p.reserved, p.total)
            self.assertLessEqual(0, p.in_flight)
            self.assertLessEqual(p.in_flight, p.reserved - p.successful - p.failed)
            if predicate(update):
                return update

    async def test_450_initial_300_threshold_259_260_and_no_duplicate_reservations(self):
        translator = RecordingTranslator()
        service = TranslationService(translator)
        session = service.open_man(man_document())
        self.assertEqual(translator.calls, [])
        self.assertEqual(session.progress.reserved, 0)
        stream = session.updates()
        self.addAsyncCleanup(close_iterator, stream)
        first = await anext(stream)
        self.assertEqual(first.progress.reserved, 300)
        await self.read_until(stream, lambda u: u.progress.successful == 300)
        await session.advance(259)
        self.assertEqual(session.progress.reserved, 300)
        await asyncio.gather(*(session.advance(260) for _ in range(10)))
        self.assertEqual(session.progress.reserved, 450)
        final = await self.read_until(stream, lambda u: u.progress.successful == 450)
        self.assertEqual(final.progress, TranslationProgress(450, 450, 0, 450, 0))
        self.assertEqual(sum(len(items) for _, items in translator.calls), 450)
        self.assertTrue(all(len(items) <= 20 for _, items in translator.calls))
        await session.aclose()
        with self.assertRaises(StopAsyncIteration):
            await anext(stream)

    async def test_200_increment_and_six_worker_bound_with_large_document(self):
        translator = RecordingTranslator()
        translator.gate = asyncio.Event()
        session = TranslationService(translator).open_man(man_document(950))
        stream = session.updates()
        self.addAsyncCleanup(close_iterator, stream)
        await anext(stream)
        await asyncio.wait_for(translator.six_started.wait(), 1)
        self.assertEqual(translator.maximum, 6)
        self.assertEqual(len(translator.calls), 6)
        await session.advance(260)
        self.assertEqual(session.progress.reserved, 500)
        await session.advance(460)
        self.assertEqual(session.progress.reserved, 700)
        translator.gate.set()
        await self.read_until(stream, lambda u: u.progress.successful == 700)
        self.assertLessEqual(translator.maximum, 6)

    async def test_reverse_completion_keeps_ids_and_failure_retry_counts(self):
        gates = {i: asyncio.Event() for i in range(3)}
        started = asyncio.Event()
        attempts = {}
        calls = 0
        async def batch(units):
            nonlocal calls
            calls += 1
            if calls == 3:
                started.set()
            index = int(units[0].id.rsplit(":", 1)[1]) // 20
            await gates[index].wait()
            attempts[index] = attempts.get(index, 0) + 1
            if index == 1 and attempts[index] == 1:
                return Result.failure(Failure("NETWORK", "일시적 오류", True))
            return Result.success(tuple(UnitPatch(unit.id, "translated", "번역 " + unit.id, None) for unit in units))
        session = ManSession(man_document(60), batch)
        stream = session.updates()
        self.addAsyncCleanup(close_iterator, stream)
        await anext(stream)
        await asyncio.wait_for(started.wait(), 1)
        gates[2].set()
        first = await self.read_until(stream, lambda u: bool(u.patches))
        self.assertEqual(first.patches[0].unit_id, "tar:man:40")
        gates[1].set()
        gates[0].set()
        failed = await self.read_until(stream, lambda u: u.progress.successful == 40 and u.progress.failed == 20)
        self.assertEqual(failed.progress.reserved, 60)
        ids = tuple(f"tar:man:{i}" for i in range(20, 40))
        await session.retry(ids + ids + ("unknown", "other:man:1"))
        await session.retry(ids)
        final = await self.read_until(stream, lambda u: u.progress.successful == 60)
        self.assertEqual(final.progress.failed, 0)
        self.assertEqual(attempts, {2: 1, 1: 2, 0: 1})

    async def test_zero_document_and_single_consumer(self):
        async def batch(units):
            self.fail("empty document must not translate")
        session = ManSession(man_document(0), batch)
        stream = session.updates()
        self.addAsyncCleanup(close_iterator, stream)
        update = await anext(stream)
        self.assertEqual(update.progress, TranslationProgress(0, 0, 0, 0, 0))
        with self.assertRaises(RuntimeError):
            await anext(session.updates())

    async def test_cancellation_closes_workers_and_preserves_cancelled_error(self):
        translator = RecordingTranslator()
        translator.gate = asyncio.Event()
        session = TranslationService(translator).open_man(man_document(300))
        stream = session.updates()
        first_patch_wait = asyncio.Event()
        async def consume():
            async for update in stream:
                if update.progress.in_flight == 120:
                    first_patch_wait.set()
        task = asyncio.create_task(consume())
        await asyncio.wait_for(first_patch_wait.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(session._closed)
        self.assertTrue(all(worker.done() for worker in session._workers))
        self.assertEqual(translator.active, 0)

    async def test_cached_units_count_as_success_without_llm(self):
        async def batch(units):
            return Result.success(tuple(UnitPatch(unit.id, "cached", "캐시", None) for unit in units))
        session = ManSession(man_document(3), batch)
        stream = session.updates()
        self.addAsyncCleanup(close_iterator, stream)
        await anext(stream)
        final = await self.read_until(stream, lambda u: u.progress.successful == 3)
        self.assertEqual({patch.state for patch in final.patches}, {"cached"})
