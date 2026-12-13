import json
import unittest

from support import *
from tman.enrichment import EnrichmentService
from tman.privacy import safe_context


class FakeJSON:
    model = "fake-model"

    def __init__(self):
        self.calls = []
        self.output = None

    async def request_json(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs["schema_name"] == "easy_explanations":
            output = {"introduction": "파일을 묶는 도구입니다.", "examples": [
                {"example_id": "tar:ex", "text": "목록을 보여줍니다."}]}
        else:
            output = {"recommendations": [
                {"title": "목록", "description": "추정 경로 archive.tar 사용", "command": "tar -tf archive.tar"}]}
        return Result.success(self.output if self.output is not None else output)


class EnrichmentTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.llm = FakeJSON()
        self.store = MemoryStore()
        self.service = EnrichmentService(self.llm, self.store, command_text)

    async def test_explanations_are_separate_and_cached_with_stable_ids(self):
        result = await self.service.explain(page())
        self.assertEqual(result.value.document_id, "tar:doc")
        self.assertEqual(result.value.examples[0].example_id, "tar:ex")
        again = await self.service.explain(page())
        self.assertEqual(result.value, again.value)
        self.assertEqual(len(self.llm.calls), 1)
        self.assertEqual(self.store.sets[0][0], "explanations")

    async def test_wrong_ids_duplicates_and_malformed_explanations_are_rejected(self):
        for data in ({"introduction": "", "examples": []},
                     {"introduction": "설명", "examples": [{"example_id": "other", "text": "설명"}]},
                     {"introduction": "설명", "examples": [{"example_id": "tar:ex", "text": 3}]}):
            self.llm.output = data
            self.assertEqual((await self.service.explain(page())).error.code, "INVALID_RESPONSE")
        self.assertEqual(self.store.sets, [])

    async def test_recommendation_safety_and_maximum_three(self):
        self.llm.output = {"recommendations": [
            {"title": "다른 명령", "description": "설명", "command": "curl https://x.invalid"},
            {"title": "우회", "description": "설명", "command": "env tar -tf a"},
            {"title": "정상", "description": "추정 경로 a 사용", "command": "tar -tf a"}]}
        result = await self.service.recommend(page(), safe_context(goal="목록"))
        self.assertEqual(len(result.value), 1)
        self.assertEqual(result.value[0].command.copy, "tar -tf a")
        cached = self.store.sets[0][2]["data"]
        self.assertEqual(len(cached["recommendations"]), 1)
        self.assertNotIn("curl", json.dumps(cached))
        self.llm.output = {"recommendations": [{"title": "목록", "description": "설명", "command": "tar -tf a"}] * 4}
        self.assertEqual((await self.service.recommend(page(), safe_context(goal="다른 목표"))).error.code, "INVALID_RESPONSE")

    async def test_goal_context_cache_separation_and_revalidation(self):
        context = safe_context(file_path="/safe/main.py", cursor_line=1, snippet="print(1)", goal="목록")
        first = await self.service.recommend(page(), context)
        second = await self.service.recommend(page(), context)
        self.assertEqual(first, second)
        self.assertEqual(len(self.llm.calls), 1)
        await self.service.recommend(page(), safe_context(goal="다른 목표"))
        self.assertEqual(len(self.llm.calls), 2)
        record = self.store.values[self.store.sets[0][0], self.store.sets[0][1]]
        record["data"]["recommendations"][0]["command"] = "curl https://x.invalid"
        cached = await self.service.recommend(page(), context)
        self.assertEqual(cached.value, ())
        self.assertEqual(len(self.llm.calls), 2)
        self.assertNotIn("print(1)", json.dumps(record))

    async def test_goals_snippets_paths_are_filtered_again_before_network(self):
        untrusted = SafeContext("/safe/main.py", 1, "password=SNIPPET_PRIVATE_MARKER",
                                "API_KEY=GOAL_PRIVATE_MARKER", "forged-fingerprint")
        await self.service.recommend(page(), untrusted)
        sent = json.dumps(self.llm.calls[0]["data"], ensure_ascii=False)
        persisted = json.dumps(self.store.sets, ensure_ascii=False)
        for secret in ("SNIPPET_PRIVATE_MARKER", "GOAL_PRIVATE_MARKER", "forged-fingerprint"):
            self.assertNotIn(secret, sent)
            self.assertNotIn(secret, persisted)
        self.assertIn("***", sent)

    async def test_cache_failure_is_nonfatal_and_bad_model_output_not_cached(self):
        self.store.fail_get = True
        self.store.fail_set = True
        result = await self.service.explain(page())
        self.assertTrue(result.is_ok)
        self.assertIn("CACHE_IO", [issue.code for issue in result.warnings])
        self.store.sets.clear()
        self.llm.output = {"recommendations": [{"title": "sk-PRIVATEFAKEMARKER", "description": "x", "command": "tar -tf a"}]}
        result = await self.service.recommend(page(), safe_context(goal="목록"))
        self.assertEqual(result.error.code, "INVALID_RESPONSE")
        self.assertEqual(self.store.sets, [])
