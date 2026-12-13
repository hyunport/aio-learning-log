import asyncio
import contextlib
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

from support import *
from tman import cli
from tman.controller import TmanController
from tman.translator import TranslationService


class ControllerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.core = FakeCore()

    def controller(self, *, translation=None, context=None, enrichment=None):
        controller = TmanController(core=self.core.services(), translation=translation,
                                    context=context, enrichment=enrichment)
        self.addAsyncCleanup(controller.aclose)
        return controller

    async def test_begin_query_is_synchronous_and_invalid_input_preserves_active_token(self):
        controller = self.controller()
        first = controller.begin_query(" TAR ")
        self.assertEqual(first.value.command, "tar")
        self.assertEqual(self.core.fetches, [])
        for bad in ("", "../tar", "foo..bar", "tar --help", "tar;ls", "a/b", "é", "tar\x00"):
            self.assertEqual(controller.begin_query(bad).error.code, "INVALID_COMMAND")
            self.assertEqual(controller.active_token, first.value)
        second = controller.begin_query("tar", "new goal")
        self.assertEqual(second.value.generation, first.value.generation + 1)

    async def test_text_queries_never_fetch_man_and_notice_missing_key_once(self):
        controller = self.controller()
        token = controller.begin_query("tar", "goal", mode="text").value
        events = await collect_initial(controller, token)
        self.assertEqual(self.core.fetches, [("tldr", "tar")])
        self.assertEqual(sum(isinstance(event, SourcesFinished) for event in events), 1)
        self.assertEqual(sum(isinstance(event, InitialWorkFinished) for event in events), 1)
        self.assertEqual(sum(isinstance(event, Notice) and event.issue.code == "AUTH" for event in events), 1)
        self.assertTrue(all(event.token == token for event in events))

    async def test_man_and_tldr_load_in_parallel_without_waiting_for_tldr(self):
        self.core.tldr_gate = asyncio.Event()
        controller = self.controller()
        token = controller.begin_query("tar").value
        stream = controller.events(token)
        first = await asyncio.wait_for(anext(stream), 1)
        self.assertIsInstance(first, ManLoaded)
        self.assertTrue(self.core.tldr_started.is_set())
        self.assertTrue(self.core.man_started.is_set())
        self.assertFalse(self.core.tldr_gate.is_set())
        await stream.aclose()

    async def test_source_finished_precedes_enrichment_and_initial_finished_waits_for_it(self):
        gate = asyncio.Event()
        class Enrichment:
            async def explain(self, page):
                await gate.wait()
                return Result.success(ExplanationSet(page.document_id, "설명", ()))
            async def recommend(self, page, context):
                return Result.success(())
        controller = self.controller(enrichment=Enrichment())
        token = controller.begin_query("tar", mode="text").value
        stream = controller.events(token)
        events = []
        while True:
            event = await asyncio.wait_for(anext(stream), 1)
            events.append(event)
            if isinstance(event, SourcesFinished):
                break
        self.assertFalse(any(isinstance(event, InitialWorkFinished) for event in events))
        gate.set()
        while not isinstance(events[-1], InitialWorkFinished):
            events.append(await asyncio.wait_for(anext(stream), 1))
        self.assertTrue(any(isinstance(event, ExplanationsReady) for event in events))
        await stream.aclose()

    async def test_suggestions_only_for_not_found(self):
        for code in ("NOT_FOUND", "NETWORK"):
            core = FakeCore()
            core.tldr_result = Result.failure(Failure(code, "조회 실패"))
            controller = TmanController(core=core.services(), translation=None, context=None, enrichment=None)
            try:
                token = controller.begin_query("gti", mode="text").value
                events = await collect_initial(controller, token)
                self.assertEqual(any(isinstance(event, SuggestionsReady) for event in events), code == "NOT_FOUND")
                self.assertEqual(len(core.suggestion_calls), 1 if code == "NOT_FOUND" else 0)
            finally:
                await controller.aclose()

    async def test_stale_completion_after_cancel_is_discarded_and_new_query_continues(self):
        gate = asyncio.Event()
        old_started = asyncio.Event()
        class CancellationResistantCore(FakeCore):
            async def fetch_tldr(self, command):
                if command == "old":
                    old_started.set()
                    while not gate.is_set():
                        try:
                            await gate.wait()
                        except asyncio.CancelledError:
                            continue
                return Result.success(page(command))
        core = CancellationResistantCore()
        controller = TmanController(core=core.services(), translation=None, context=None, enrichment=None)
        self.addAsyncCleanup(controller.aclose)
        first = controller.begin_query("old", mode="text").value
        old_events = []
        async def consume_old():
            async for event in controller.events(first):
                old_events.append(event)
        task = asyncio.create_task(consume_old())
        await asyncio.wait_for(old_started.wait(), 1)
        second = controller.begin_query("new", mode="text").value
        events = await asyncio.wait_for(collect_initial(controller, second), 1)
        self.assertTrue(all(event.token == second for event in events))
        self.assertTrue(any(isinstance(event, TldrLoaded) and event.result.value.name == "new" for event in events))
        gate.set()
        await asyncio.wait_for(task, 1)
        self.assertFalse(any(isinstance(event, TldrLoaded) for event in old_events))

    async def test_context_finishing_after_goal_change_cannot_start_old_recommendation(self):
        gate, started = asyncio.Event(), asyncio.Event()
        calls = []
        class Context:
            async def collect(self, goal):
                if goal == "old":
                    started.set()
                    await gate.wait()
                return Result.success(SafeContext(None, None, None, goal, "ignored"))
        class Enrichment:
            async def explain(self, page):
                return Result.success(ExplanationSet(page.document_id, "설명", ()))
            async def recommend(self, page, context):
                calls.append(context.goal)
                return Result.success(())
        controller = self.controller(context=Context(), enrichment=Enrichment())
        old = controller.begin_query("tar", "old", mode="text").value
        task = asyncio.create_task(collect_initial(controller, old))
        await asyncio.wait_for(started.wait(), 1)
        new = controller.begin_query("tar", "new", mode="text").value
        await collect_initial(controller, new)
        gate.set()
        await task
        self.assertEqual(calls, ["new"])

    async def test_man_activation_before_document_load_and_stale_scroll_are_safe(self):
        self.core.man_gate = asyncio.Event()
        translation = TranslationService(RecordingTranslator())
        controller = self.controller(translation=translation)
        token = controller.begin_query("tar").value
        await controller.activate_man(token)
        await controller.advance_man(token, last_visible_target=100)
        stream = controller.events(token)
        seen = []
        async def consume():
            async for event in stream:
                seen.append(event)
                if isinstance(event, TranslationUpdated) and event.update.progress is not None and event.update.progress.successful == 5:
                    return
        task = asyncio.create_task(consume())
        await asyncio.wait_for(self.core.man_started.wait(), 1)
        self.core.man_gate.set()
        await asyncio.wait_for(task, 2)
        await controller.activate_man(token)
        await controller.advance_man(QueryToken(999, "old"), last_visible_target=100)
        await controller.retry_man(QueryToken(999, "old"), unit_ids=("x",))
        self.assertTrue(any(isinstance(event, ManLoaded) for event in seen))
        await stream.aclose()

    async def test_autocomplete_preserves_request_id_and_prefix(self):
        reply = await self.controller().autocomplete("ta", request_id=17)
        self.assertEqual((reply.request_id, reply.prefix), (17, "ta"))
        self.assertEqual(reply.result.value, (Completion("tar"),))

    async def test_unexpected_exception_is_sanitized_and_loading_finishes(self):
        async def broken(command):
            raise RuntimeError("sk-PRIVATEFAKEMARKER Authorization unsafe")
        self.core.fetch_tldr = broken
        controller = self.controller()
        events = await collect_initial(controller, controller.begin_query("tar", mode="text").value)
        loaded = next(event for event in events if isinstance(event, TldrLoaded))
        self.assertEqual(loaded.result.error.code, "INTERNAL")
        self.assertNotIn("PRIVATEFAKEMARKER", str(events))
        self.assertIsInstance(events[-1], InitialWorkFinished)

    async def test_cancelled_consumer_cleans_query_and_tasks(self):
        self.core.tldr_gate = asyncio.Event()
        controller = self.controller()
        token = controller.begin_query("tar", mode="text").value
        task = asyncio.create_task(collect_initial(controller, token))
        await self.core.tldr_started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertNotIn(token, controller._queries)
        self.assertIsNone(controller.active_token)

    async def test_concurrent_shutdown_closes_core_only_once(self):
        controller = self.controller()
        await asyncio.gather(controller.aclose(), controller.aclose(), controller.aclose())
        await controller.aclose()
        self.assertEqual(self.core.closed, 1)
        self.assertEqual(controller.begin_query("tar").error.code, "INTERNAL")

    async def test_shutdown_waits_for_an_already_closing_query(self):
        cancelled, release = asyncio.Event(), asyncio.Event()
        async def resistant(command):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                await release.wait()
            return Result.success(page(command))
        self.core.fetch_tldr = resistant
        controller = self.controller()
        token = controller.begin_query("tar", mode="text").value
        stream = controller.events(token)
        consumer = asyncio.create_task(anext(stream))
        # Wait for the actual service coroutine, not a timing assumption.
        while not controller._queries[token].tasks or len(controller._queries[token].tasks) < 2:
            await asyncio.sleep(0)
        close = asyncio.create_task(controller.close_query(token))
        await asyncio.wait_for(cancelled.wait(), 1)
        shutdown = asyncio.create_task(controller.aclose())
        await asyncio.sleep(0)
        self.assertEqual(self.core.closed, 0)
        self.assertFalse(shutdown.done())
        release.set()
        await asyncio.wait_for(asyncio.gather(close, shutdown), 1)
        with self.assertRaises(StopAsyncIteration):
            await consumer
        self.assertEqual(self.core.closed, 1)

    async def test_shutdown_error_does_not_expose_raw_exception(self):
        async def broken_close():
            raise RuntimeError("sk-PRIVATEFAKEMARKER")
        services = CoreServices(self.core, self.core, self.core.store, broken_close)
        controller = TmanController(core=services, translation=None, context=None, enrichment=None)
        with self.assertLogs("tman.controller", level="WARNING") as logs:
            await controller.aclose()
        self.assertNotIn("PRIVATEFAKEMARKER", "\n".join(logs.output))


class TextCLITests(unittest.IsolatedAsyncioTestCase):
    async def test_text_success_translation_and_goal_recommendations(self):
        from tman.enrichment import EnrichmentService
        from test_enrichment import FakeJSON
        core = FakeCore()
        controller = TmanController(core=core.services(), translation=TranslationService(RecordingTranslator()),
            context=None, enrichment=EnrichmentService(FakeJSON(), core.store, command_text))
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = await cli.run_text("tar", goal="목록", controller=controller)
        self.assertEqual(code, 0)
        self.assertIn("한국어", output.getvalue())
        self.assertIn("tar -tf archive.tar", output.getvalue())
        self.assertIn("추정 경로", output.getvalue())
        self.assertEqual(core.fetches, [("tldr", "tar")])
        self.assertEqual(core.closed, 1)

    async def test_text_failure_and_enrichment_failure_exit_codes(self):
        for fail_source, expected in [(False, 0), (True, 1)]:
            core = FakeCore()
            if fail_source:
                core.tldr_result = Result.failure(Failure("NOT_FOUND", "문서가 없습니다"))
            controller = TmanController(core=core.services(), translation=None, context=None, enrichment=None)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(await cli.run_text("tar", goal="목록", controller=controller), expected)
            self.assertEqual(core.closed, 1)

    async def test_tui_run_async_and_cleanup_stay_on_the_same_loop(self):
        core = FakeCore()
        controller = TmanController(core=core.services(), translation=None, context=None, enrichment=None)
        seen = []
        class FakeApp:
            def __init__(self, **kwargs):
                seen.append(kwargs)
            async def run_async(self):
                seen.append(asyncio.get_running_loop())
        module = types.ModuleType("tman.app")
        module.TmanApp = FakeApp
        with patch.dict(sys.modules, {"tman.app": module}):
            self.assertEqual(await cli._run_tui(controller, "tar", "goal"), 0)
        self.assertIs(seen[0]["controller"], controller)
        self.assertEqual(seen[0]["initial_goal"], "goal")
        self.assertIs(seen[1], asyncio.get_running_loop())
        self.assertEqual(core.closed, 1)

    async def test_composition_uses_core_store_and_one_shared_controller_limiter(self):
        core = FakeCore()
        documents = types.ModuleType("tman.documents")
        documents.build_core = lambda **kwargs: core.services()
        parser = types.ModuleType("tman.parser")
        parser.render_command = command_text
        with patch.dict(sys.modules, {"tman.documents": documents, "tman.parser": parser}), patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-fake"}, clear=True):
            controller = cli.build_controller()
        self.assertIs(controller.translation.cache.store, core.store)
        self.assertIs(controller.translation.translator, controller.enrichment.llm)
        self.assertIs(controller.enrichment.llm.limiter, controller.llm_limiter)
        self.assertEqual(core.fetches, [])
        await controller.aclose()


class CLIParsingTests(unittest.TestCase):
    def test_help_and_usage_errors_do_not_build_or_load_ui(self):
        with patch.object(cli, "build_controller") as build:
            for argv, expected in [(["--help"], 0), (["--text"], 2), (["-g"], 2),
                                   (["--unknown"], 2), (["../tar", "--text"], 2)]:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(cli.main(argv), expected)
            build.assert_not_called()

    def test_main_text_routes_flags_without_importing_tui(self):
        core = FakeCore()
        controller = TmanController(core=core.services(), translation=None, context=None, enrichment=None)
        with patch.object(cli, "build_controller", return_value=controller), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["tar", "--text", "-g", "목록"]), 0)
        self.assertEqual(core.fetches, [("tldr", "tar")])
        self.assertEqual(core.closed, 1)

    def test_cold_import_has_no_dotenv_ui_db_or_network_side_effects(self):
        code = '''
import sys, sqlite3, socket
sys.path.insert(0, sys.argv[1])
def forbidden(*args, **kwargs):
    raise AssertionError("external access during import")
sqlite3.connect = forbidden
socket.create_connection = forbidden
from tman import cli, controller, context, privacy, translator, translation_cache, man_translation, enrichment
assert "dotenv" not in sys.modules
assert "textual" not in sys.modules
print("IMPORT_OK")
'''
        result = subprocess.run([sys.executable, "-I", "-c", code,
            str(Path(__file__).resolve().parents[1] / "src")], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "IMPORT_OK")
