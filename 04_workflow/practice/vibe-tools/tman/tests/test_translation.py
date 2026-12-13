import asyncio
import json
import re
import tempfile
import unittest

from support import *
import httpx

from tman.translator import OpenAITranslator, TranslationService, mask_tokens, restore_tokens, preserves_tokens
from tman.translation_cache import TranslationCache


def response(items, **extra):
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
        "content": json.dumps({"items": items} | extra)}}]})


class TranslatorTests(unittest.IsolatedAsyncioTestCase):
    async def client(self, handler):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        return client

    async def test_json_contract_default_model_and_nominal_titles(self):
        requests = []
        def handler(request):
            data = json.loads(request.content)
            requests.append(data)
            items = json.loads(data["messages"][1]["content"])["items"]
            return response(["한국어 " + item for item in items])
        translator = OpenAITranslator(api_key="test-not-a-real-key", client=await self.client(handler))
        result = await translator.translate(("Use `tar` with --file in /tmp/archive.tar",), kind="tldr_example_title")
        self.assertTrue(result.is_ok)
        self.assertIn("`tar`", result.value[0])
        self.assertIn("--file", result.value[0])
        self.assertIn("/tmp/archive.tar", result.value[0])
        self.assertEqual(requests[0]["model"], "gpt-4.1-mini")
        self.assertEqual(requests[0]["response_format"]["type"], "json_schema")
        self.assertIn("noun phrases", requests[0]["messages"][0]["content"])
        sent = json.loads(requests[0]["messages"][1]["content"])
        self.assertEqual(set(sent), {"items"})
        self.assertNotIn("/tmp/archive.tar", json.dumps(sent))

    async def test_status_mapping_and_two_additional_retries(self):
        for status, code, attempts in [(401, "AUTH", 1), (403, "AUTH", 1), (400, "INVALID_RESPONSE", 1),
                                       (429, "RATE_LIMIT", 3), (500, "REMOTE_SERVER", 3), (504, "TIMEOUT", 3)]:
            calls, delays = [], []
            def handler(request):
                calls.append(request)
                return httpx.Response(status, text="Authorization: sk-FAKEPRIVATEVALUE", headers={"Retry-After": "0"})
            async def sleep(delay):
                delays.append(delay)
            with self.subTest(status=status):
                translator = OpenAITranslator(api_key="fake", client=await self.client(handler), sleep=sleep)
                result = await translator.translate(("Text.",), kind="man_prose")
                self.assertEqual(result.error.code, code)
                self.assertEqual(len(calls), attempts)
                self.assertEqual(len(delays), attempts - 1)
                self.assertNotIn("FAKEPRIVATEVALUE", result.error.message)

    async def test_network_and_timeout_are_sanitized_and_retried(self):
        for exception, code in [(httpx.ConnectError, "NETWORK"), (httpx.ReadTimeout, "TIMEOUT")]:
            calls = []
            def handler(request):
                calls.append(request)
                raise exception("sk-FAKEPRIVATEVALUE", request=request)
            async def sleep(delay):
                pass
            translator = OpenAITranslator(api_key="fake", client=await self.client(handler), sleep=sleep)
            result = await translator.translate(("Text.",), kind="man_option")
            self.assertEqual(result.error.code, code)
            self.assertEqual(len(calls), 3)
            self.assertNotIn("FAKEPRIVATEVALUE", str(result))

    async def test_retry_releases_slot_and_can_be_cancelled(self):
        limiter = asyncio.Semaphore(1)
        sleeping = asyncio.Event()
        never = asyncio.Event()
        async def sleep(delay):
            self.assertFalse(limiter.locked())
            sleeping.set()
            await never.wait()
        translator = OpenAITranslator(api_key="fake", limiter=limiter,
            client=await self.client(lambda request: httpx.Response(429)), sleep=sleep)
        task = asyncio.create_task(translator.translate(("Text.",), kind="man_prose"))
        await asyncio.wait_for(sleeping.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_malformed_response_is_not_retried(self):
        cases = [httpx.Response(200, text="not JSON"), response([]), response([""]),
                 response([3]), response(["ok"], extra=True),
                 httpx.Response(200, json={"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]}),
                 httpx.Response(200, json={"choices": [{"message": {"refusal": "no", "content": "{}"}}]})]
        for invalid in cases:
            calls = []
            def handler(request):
                calls.append(request)
                return invalid
            translator = OpenAITranslator(api_key="fake", client=await self.client(handler))
            result = await translator.translate(("Text.",), kind="man_prose")
            self.assertEqual(result.error.code, "INVALID_RESPONSE")
            self.assertEqual(len(calls), 1)

    async def test_changed_duplicate_or_reordered_markers_fail(self):
        for mutation in (lambda s: s.replace("__TMAN_", "__BROKEN_", 1),
                         lambda s: s + re.findall(r"__TMAN_[0-9a-f]+_\d+__", s)[0],
                         lambda s: " ".join(reversed(re.findall(r"__TMAN_[0-9a-f]+_\d+__", s)))):
            def handler(request):
                item = json.loads(json.loads(request.content)["messages"][1]["content"])["items"][0]
                return response([mutation(item)])
            translator = OpenAITranslator(api_key="fake", client=await self.client(handler))
            result = await translator.translate(("Use `tar` and --file",), kind="man_prose")
            self.assertEqual(result.error.code, "TOKEN_CHANGED")

    async def test_key_absence_secrets_invalid_kind_and_empty_batch(self):
        calls = []
        translator = OpenAITranslator(api_key="", client=await self.client(lambda request: calls.append(request)))
        self.assertEqual((await translator.translate(("Text.",), kind="man_prose")).error.code, "AUTH")
        self.assertEqual((await translator.translate((), kind="man_prose")).value, ())
        self.assertEqual((await translator.translate(("API_KEY=TEST_SECRET_123",), kind="man_prose")).error.code, "CONTEXT_REDACTED")
        self.assertEqual((await translator.translate(("Text.",), kind="recommendation")).error.code, "INVALID_RESPONSE")
        self.assertEqual(calls, [])

    async def test_redirects_do_not_forward_credentials(self):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(307, headers={"Location": "https://other.invalid/"})
        translator = OpenAITranslator(api_key="fake", client=await self.client(handler))
        self.assertEqual((await translator.translate(("Text.",), kind="man_prose")).error.code, "INVALID_RESPONSE")
        self.assertEqual(len(requests), 1)

    async def test_global_semaphore_bounds_all_json_requests(self):
        active = maximum = started = 0
        six = asyncio.Event()
        gate = asyncio.Event()
        async def handler(request):
            nonlocal active, maximum, started
            active += 1
            started += 1
            maximum = max(maximum, active)
            if started == 6:
                six.set()
            try:
                await gate.wait()
                return response(["번역"])
            finally:
                active -= 1
        translator = OpenAITranslator(api_key="fake", limiter=asyncio.Semaphore(6), client=await self.client(handler))
        tasks = [asyncio.create_task(translator.translate(("Text.",), kind="man_prose")) for _ in range(9)]
        await asyncio.wait_for(six.wait(), 1)
        self.assertEqual(started, 6)
        gate.set()
        results = await asyncio.gather(*tasks)
        self.assertTrue(all(result.is_ok for result in results))
        self.assertEqual(maximum, 6)


class TranslationServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = MemoryStore()
        self.translator = RecordingTranslator()
        self.cache = TranslationCache(self.store, model="fake-model")
        self.service = TranslationService(self.translator, self.cache)

    async def test_tldr_kinds_overlay_and_repeat_cache_hits(self):
        original = page()
        updates = [update async for update in self.service.translate_tldr(original)]
        self.assertEqual({kind for kind, _ in self.translator.calls}, {"tldr_description", "tldr_example_title"})
        self.assertTrue(all(update.progress is None for update in updates))
        self.assertEqual(sum(len(update.patches) for update in updates), 2)
        before = len(self.translator.calls)
        again = [update async for update in self.service.translate_tldr(original)]
        self.assertEqual(len(self.translator.calls), before)
        self.assertEqual({patch.state for update in again for patch in update.patches}, {"cached"})
        self.assertEqual(original.source.language, "en")
        self.assertEqual(original.examples[0].command.copy, "tar -tf archive.tar")

    async def test_korean_source_skips_llm(self):
        self.assertEqual([update async for update in self.service.translate_tldr(page(language="ko"))], [])
        self.assertEqual(self.translator.calls, [])

    async def test_protected_sequence_duplicates_and_substrings(self):
        source = "tar targets tar with --file --file"
        tokens = ("tar", "tar", "--file", "--file")
        masked, pairs = mask_tokens(source, tokens)
        self.assertEqual(restore_tokens(masked, pairs), source)
        self.assertTrue(preserves_tokens(source, source, tokens))
        self.assertFalse(preserves_tokens(source, "tar targets with --file --file", tokens))
        self.assertFalse(preserves_tokens(source, "--file tar tar --file", tokens))

    async def test_invalid_or_empty_batch_result_fails_without_caching(self):
        for mutation in (lambda values: (), lambda values: ("",), lambda values: (3,)):
            self.translator.mutate = mutation
            result = await self.service.translate_batch((TextUnit("u", "man_prose", "Text.", ()),))
            self.assertEqual(result.value[0].state, "failed")
        self.assertEqual(self.store.sets, [])

    async def test_token_failure_is_not_cached_and_source_is_retained(self):
        unit = TextUnit("u", "man_prose", "Use `tar`.", ("`tar`",))
        self.translator.mutate = lambda values: ("토큰을 버린 번역",)
        patch = (await self.service.translate_batch((unit,))).value[0]
        self.assertEqual(patch.error.code, "TOKEN_CHANGED")
        self.assertIsNone(patch.text)
        self.assertEqual(unit.source, "Use `tar`.")
        self.assertEqual(self.store.sets, [])

    async def test_long_unit_is_not_truncated_and_only_one_patch_is_counted(self):
        service = TranslationService(self.translator, self.cache, max_chars=128)
        source = "Begin " + "long text " * 100 + "`tar` End."
        unit = TextUnit("long", "man_prose", source, ("`tar`",))
        result = await service.translate_batch((unit,))
        self.assertEqual(len(result.value), 1)
        self.assertEqual(result.value[0].state, "translated")
        self.assertIn("Begin", result.value[0].text)
        self.assertIn("`tar` End.", result.value[0].text)
        self.assertEqual(result.value[0].text.replace("한국어 ", ""), source)
        self.assertGreater(len(self.translator.calls), 1)
        self.assertTrue(all(len(items) <= 20 and sum(map(len, items)) <= 128 for _, items in self.translator.calls))

    async def test_cache_write_failure_keeps_valid_translation(self):
        self.store.fail_set = True
        result = await self.service.translate_batch((TextUnit("u", "man_prose", "Text.", ()),))
        self.assertEqual(result.value[0].state, "translated")
        self.assertIn("CACHE_IO", [warning.code for warning in result.warnings])

    async def test_cache_metadata_keys_corruption_and_token_revalidation(self):
        unit = TextUnit("u", "man_prose", "Use `tar`.", ("`tar`",))
        await self.service.translate_batch((unit,))
        record = self.store.values["translations", self.cache.key(unit)]
        self.assertEqual(set(record), {"schema_version", "kind", "model", "prompt_version",
                                      "target_language", "source_hash", "translation", "created_at"})
        self.assertNotIn(unit.source, json.dumps({key: val for key, val in record.items() if key != "translation"}))
        for field, invalid in [("translation", "토큰 없음"), ("schema_version", True),
                               ("created_at", "2026-01-01T00:00:00"), ("model", "wrong")]:
            saved = record[field]
            record[field] = invalid
            result = await self.cache.get(unit)
            self.assertIsNone(result.value)
            self.assertEqual(result.warnings[0].code, "CACHE_INVALID")
            record[field] = saved
        self.assertNotEqual(self.cache.key(unit), TranslationCache(self.store, model="other").key(unit))
        other = TextUnit("u", "tldr_example_title", unit.source, unit.protected_tokens)
        self.assertNotEqual(self.cache.key(unit), self.cache.key(other))
        versions = dict(self.cache.prompt_versions)
        versions[unit.kind] = "new-v2"
        self.assertNotEqual(self.cache.key(unit), TranslationCache(self.store, model="fake-model", prompt_versions=versions).key(unit))

    async def test_persistent_records_are_reusable_by_new_adapter_instances(self):
        with tempfile.TemporaryDirectory() as root:
            unit = TextUnit("u", "man_prose", "Text.", ())
            first = TranslationCache(DiskStoreFake(root), model="fake-model")
            self.assertTrue((await first.put(unit, "번역문")).is_ok)
            second = TranslationCache(DiskStoreFake(root), model="fake-model")
            self.assertEqual((await second.get(unit)).value, "번역문")
            self.assertTrue((Path(root) / "translations" / (second.key(unit) + ".json")).exists())
