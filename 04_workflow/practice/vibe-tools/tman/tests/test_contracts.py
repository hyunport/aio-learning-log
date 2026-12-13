"""Standalone contract tests; run with Python 3.13 unittest or pytest.

Expected names, fields, defaults, literals, and signatures come from
IMP-PLAN.md sections 3–5 (and the referenced event definitions in 6.1).
No real network, environment configuration, cache, or database is used.
"""

from __future__ import annotations

import ast
import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import FrozenInstanceError, MISSING, fields, is_dataclass
from datetime import datetime, timezone
import inspect
from pathlib import Path
import unittest
from typing import Literal, get_args, get_origin, get_type_hints

try:
    from tman import contracts as c
except ImportError:
    import contracts as c


# Optional annotations do not imply default arguments. Only the five defaults
# explicitly specified in section 4.1 are allowed below.
DTO_FIELDS = {
    "Failure": {"code": c.ErrorCode, "message": str, "retryable": bool},
    "Result": {"value": c.T | None, "error": c.Failure | None,
               "warnings": tuple[c.Failure, ...]},
    "QueryToken": {"generation": int, "command": str,
                   "mode": Literal["tui", "text"]},
    "TextUnit": {"id": str, "kind": c.TextKind, "source": str,
                 "protected_tokens": tuple[str, ...]},
    "CommandSpan": {"start": int, "end": int, "kind": c.SpanKind},
    "CommandText": {"raw": str, "display": str, "copy": str,
                    "spans": tuple[c.CommandSpan, ...]},
    "SourceInfo": {"language": Literal["ko", "en"],
                   "platform": Literal["common", "osx", "linux"], "url": str},
    "TldrExample": {"id": str, "description": c.TextUnit, "command": c.CommandText},
    "TldrPage": {"document_id": str, "name": str, "source": c.SourceInfo,
                 "descriptions": tuple[c.TextUnit, ...], "more_info_urls": tuple[str, ...],
                 "examples": tuple[c.TldrExample, ...], "raw_markdown": str},
    "ManBlock": {"id": str, "kind": c.ManKind, "section": str, "source": str,
                 "indent": str, "display_label": str | None, "unit": c.TextUnit | None,
                 "target_ordinal": int | None},
    "ManDocument": {"document_id": str, "command": str, "cleaned_text": str,
                    "blocks": tuple[c.ManBlock, ...],
                    "translation_units": tuple[c.TextUnit, ...]},
    "CommandIndex": {"commands": tuple[str, ...], "fetched_at": datetime, "stale": bool},
    "Completion": {"command": str},
    "Suggestion": {"command": str, "distance": int},
    "CompletionReply": {"request_id": int, "prefix": str,
                        "result": c.Result[tuple[c.Completion, ...]]},
    "UnitPatch": {"unit_id": str, "state": Literal["cached", "translated", "failed"],
                  "text": str | None, "error": c.Failure | None},
    "TranslationProgress": {"total": int, "reserved": int, "in_flight": int,
                            "successful": int, "failed": int},
    "TranslationUpdate": {"document_id": str, "patches": tuple[c.UnitPatch, ...],
                          "progress": c.TranslationProgress | None},
    "SafeContext": {"file_path": str | None, "cursor_line": int | None,
                    "snippet": str | None, "goal": str, "fingerprint": str},
    "ExampleNote": {"example_id": str, "text": str},
    "ExplanationSet": {"document_id": str, "introduction": str,
                       "examples": tuple[c.ExampleNote, ...]},
    "Recommendation": {"id": str, "title": str, "description": str,
                       "command": c.CommandText},
    "HttpResponse": {"status_code": int, "text": str,
                     "headers": tuple[tuple[str, str], ...]},
    "CoreServices": {"documents": c.DocumentPort, "lookup": c.LookupPort,
                     "store": c.JsonStorePort, "aclose": Callable[[], Awaitable[None]]},
    "TldrLoaded": {"token": c.QueryToken, "result": c.Result[c.TldrPage]},
    "ManLoaded": {"token": c.QueryToken, "result": c.Result[c.ManDocument]},
    "SuggestionsReady": {"token": c.QueryToken, "result": c.Result[tuple[c.Suggestion, ...]]},
    "TranslationUpdated": {"token": c.QueryToken, "update": c.TranslationUpdate},
    "ExplanationsReady": {"token": c.QueryToken, "result": c.Result[c.ExplanationSet]},
    "RecommendationsReady": {"token": c.QueryToken,
                             "result": c.Result[tuple[c.Recommendation, ...]]},
    "Notice": {"token": c.QueryToken, "issue": c.Failure},
    "SourcesFinished": {"token": c.QueryToken},
    "InitialWorkFinished": {"token": c.QueryToken},
}


class FakeCore:
    """Structural fake implementing the three W1 ports without I/O."""

    def __init__(self) -> None:
        self.closed = 0

    async def fetch_tldr(self, command: str) -> c.Result[c.TldrPage]:
        return c.Result.failure(c.Failure("NOT_FOUND", "문서가 없습니다"))

    async def fetch_man(self, command: str) -> c.Result[c.ManDocument]:
        return c.Result.failure(c.Failure("MAN_UNAVAILABLE", "man이 없습니다"))

    async def load_index(self) -> c.Result[c.CommandIndex]:
        return c.Result.success(c.CommandIndex((), datetime(2026, 1, 1, tzinfo=timezone.utc), False))

    async def complete(self, prefix: str, *, limit: int = 8) -> c.Result[tuple[c.Completion, ...]]:
        return c.Result.success(())

    async def suggest(self, command: str, *, limit: int = 5,
                      max_distance: int = 2) -> c.Result[tuple[c.Suggestion, ...]]:
        return c.Result.success(())

    async def get(self, namespace: c.CacheNamespace, key: str) -> c.Result[c.JsonValue | None]:
        return c.Result.success(None)

    async def set(self, namespace: c.CacheNamespace, key: str, value: c.JsonValue) -> c.Result[None]:
        return c.Result.success(None)

    async def aclose(self) -> None:
        self.closed += 1


def dto_examples() -> dict[str, object]:
    issue = c.Failure("TIMEOUT", "요청 시간이 초과되었습니다", True)
    token = c.QueryToken(1, "tar")
    command = c.CommandText("tar {{파일}}", "tar 파일", "tar 파일", (
        c.CommandSpan(0, 3, "command"), c.CommandSpan(4, 6, "placeholder")))
    description = c.TextUnit("doc:desc:0", "tldr_description", "Archive files.", ())
    title = c.TextUnit("doc:example:0:title", "tldr_example_title", "List files.", ())
    source = c.SourceInfo("en", "common", "https://example.invalid/tar.md")
    example = c.TldrExample("doc:example:0", title, command)
    page = c.TldrPage("doc", "tar", source, (description,), (), (example,), "# tar")
    unit = c.TextUnit("man:p:0", "man_prose", "Use tar.\nPreserve files.", ("tar",))
    block = c.ManBlock(unit.id, "paragraph", "DESCRIPTION", unit.source, "  ", None, unit, 0)
    document = c.ManDocument("man", "tar", unit.source, (block,), (unit,))
    patch = c.UnitPatch(unit.id, "translated", "tar를 사용합니다.", None)
    progress = c.TranslationProgress(1, 1, 0, 1, 0)
    update = c.TranslationUpdate("man", (patch,), progress)
    note = c.ExampleNote(example.id, "파일 목록을 표시합니다.")
    explanations = c.ExplanationSet("doc", "아카이브 도구입니다.", (note,))
    recommendation = c.Recommendation("rec:0", "파일 목록", "목록을 표시합니다.", command)
    core = FakeCore()
    return {
        "Failure": issue, "Result": c.Result.success(page), "QueryToken": token,
        "TextUnit": description, "CommandSpan": command.spans[0], "CommandText": command,
        "SourceInfo": source, "TldrExample": example, "TldrPage": page,
        "ManBlock": block, "ManDocument": document,
        "CommandIndex": c.CommandIndex(("git", "tar"), datetime(2026, 1, 1, tzinfo=timezone.utc), False),
        "Completion": c.Completion("tar"), "Suggestion": c.Suggestion("tar", 1),
        "CompletionReply": c.CompletionReply(7, "ta", c.Result.success((c.Completion("tar"),))),
        "UnitPatch": patch, "TranslationProgress": progress, "TranslationUpdate": update,
        "SafeContext": c.SafeContext(None, None, None, "파일 목록 보기", "safe-fingerprint"),
        "ExampleNote": note, "ExplanationSet": explanations, "Recommendation": recommendation,
        "HttpResponse": c.HttpResponse(404, "Not found", (("content-type", "text/plain"),)),
        "CoreServices": c.CoreServices(core, core, core, core.aclose),
        "TldrLoaded": c.TldrLoaded(token, c.Result.success(page)),
        "ManLoaded": c.ManLoaded(token, c.Result.success(document)),
        "SuggestionsReady": c.SuggestionsReady(token, c.Result.success((c.Suggestion("tar", 1),))),
        "TranslationUpdated": c.TranslationUpdated(token, update),
        "ExplanationsReady": c.ExplanationsReady(token, c.Result.success(explanations)),
        "RecommendationsReady": c.RecommendationsReady(token, c.Result.success((recommendation,))),
        "Notice": c.Notice(token, issue), "SourcesFinished": c.SourcesFinished(token),
        "InitialWorkFinished": c.InitialWorkFinished(token),
    }


class DTOTests(unittest.TestCase):
    def test_version_and_exact_dto_inventory(self) -> None:
        self.assertEqual(c.CONTRACT_VERSION, 1)
        actual = {name for name, value in vars(c).items()
                  if isinstance(value, type) and is_dataclass(value)}
        self.assertEqual(actual, set(DTO_FIELDS))
        self.assertEqual(set(dto_examples()), set(DTO_FIELDS))

    def test_exact_field_order_and_annotations(self) -> None:
        for name, expected in DTO_FIELDS.items():
            with self.subTest(dto=name):
                dto = getattr(c, name)
                self.assertEqual(tuple(field.name for field in fields(dto)), tuple(expected))
                self.assertEqual(get_type_hints(dto), expected)

    def test_exact_defaults_and_required_fields(self) -> None:
        defaults = {("Failure", "retryable"): False, ("QueryToken", "mode"): "tui",
                    ("Result", "value"): None, ("Result", "error"): None,
                    ("Result", "warnings"): ()}
        for name in DTO_FIELDS:
            for field in fields(getattr(c, name)):
                with self.subTest(dto=name, field=field.name):
                    self.assertIs(field.default_factory, MISSING)
                    if (name, field.name) in defaults:
                        self.assertEqual(field.default, defaults[name, field.name])
                    else:
                        self.assertIs(field.default, MISSING)
        self.assertFalse(c.Failure("INTERNAL", "오류").retryable)
        self.assertEqual(c.QueryToken(0, "tar").mode, "tui")
        self.assertEqual(c.QueryToken(1, "tar", "text").mode, "text")

    def test_every_dto_is_frozen_and_slotted(self) -> None:
        for name, instance in dto_examples().items():
            with self.subTest(dto=name):
                self.assertTrue(type(instance).__dataclass_params__.frozen)
                self.assertEqual(type(instance).__slots__, tuple(DTO_FIELDS[name]))
                self.assertFalse(hasattr(instance, "__dict__"))
                field = fields(instance)[0].name
                with self.assertRaises(FrozenInstanceError):
                    setattr(instance, field, getattr(instance, field))
                with self.assertRaises(FrozenInstanceError):
                    delattr(instance, field)
                with self.assertRaises((AttributeError, TypeError)):
                    setattr(instance, "unexpected_field", True)

    def test_dto_tuple_boundaries_are_immutable(self) -> None:
        for name, instance in dto_examples().items():
            for field, annotation in DTO_FIELDS[name].items():
                if get_origin(annotation) is tuple:
                    with self.subTest(dto=name, field=field):
                        value = getattr(instance, field)
                        self.assertIsInstance(value, tuple)
                        with self.assertRaises(AttributeError):
                            value.append(None)

    def test_exact_literal_sets(self) -> None:
        self.assertEqual(get_args(c.ErrorCode), (
            "INVALID_COMMAND", "NOT_FOUND", "NETWORK", "TIMEOUT", "RATE_LIMIT",
            "AUTH", "REMOTE_SERVER", "INVALID_RESPONSE", "TOKEN_CHANGED",
            "MAN_UNAVAILABLE", "MAN_FAILED", "CACHE_IO", "CACHE_INVALID",
            "CONTEXT_UNAVAILABLE", "CONTEXT_REDACTED", "COPY_FAILED", "INTERNAL"))
        self.assertEqual(get_args(c.TextKind), (
            "tldr_description", "tldr_example_title", "man_prose", "man_option"))
        self.assertEqual(get_args(c.SpanKind), ("text", "command", "option", "placeholder"))
        self.assertEqual(get_args(c.ManKind), (
            "heading", "paragraph", "option", "synopsis", "code", "see_also", "blank"))
        self.assertEqual(get_args(c.CacheNamespace), (
            "translations", "explanations", "recommendations"))

    def test_recursive_json_alias(self) -> None:
        args = get_args(c.JsonValue)
        self.assertEqual(set(args[:5]), {type(None), bool, int, float, str})
        self.assertEqual(get_origin(args[5]), list)
        self.assertEqual(get_origin(args[6]), dict)
        self.assertEqual(get_args(args[5]), ("JsonValue",))
        self.assertEqual(get_args(args[6]), (str, "JsonValue"))

    def test_protected_tokens_preserve_order_and_duplicates(self) -> None:
        tokens = ("tar", "--file", "tar", "--file")
        unit = c.TextUnit("u", "man_option", "tar --file tar --file", tokens)
        self.assertEqual(unit.protected_tokens, ("tar", "--file", "tar", "--file"))

    def test_unicode_span_and_raw_display_copy_are_distinct(self) -> None:
        text = dto_examples()["CommandText"]
        self.assertEqual(text.raw, "tar {{파일}}")
        self.assertEqual(text.display, "tar 파일")
        self.assertEqual(text.copy, "tar 파일")
        self.assertEqual([text.display[s.start:s.end] for s in text.spans], ["tar", "파일"])

    def test_empty_collections_and_optional_fields_remain_valid(self) -> None:
        source = c.SourceInfo("ko", "osx", "https://example.invalid/page")
        page = c.TldrPage("empty", "tar", source, (), (), (), "# tar")
        self.assertEqual(page.examples, ())
        self.assertEqual(page.source.language, "ko")
        heading = c.ManBlock("heading", "heading", "NAME", "NAME", "",
                             "NAME / 이름", None, None)
        document = c.ManDocument("empty", "tar", "NAME", (heading,), ())
        self.assertEqual(document.translation_units, ())
        self.assertIsNone(heading.unit)
        self.assertIsNone(heading.target_ordinal)

    def test_translation_patch_variants_and_progress(self) -> None:
        issue = c.Failure("TOKEN_CHANGED", "보호 토큰이 변경되었습니다")
        for state in ("cached", "translated"):
            patch = c.UnitPatch("u", state, "번역", None)
            self.assertEqual(patch.text, "번역")
            self.assertIsNone(patch.error)
        failed = c.UnitPatch("u", "failed", None, issue)
        self.assertIsNone(failed.text)
        self.assertIs(failed.error, issue)
        self.assertIsNone(c.TranslationUpdate("tldr", (), None).progress)
        self.assertEqual(c.TranslationProgress(0, 0, 0, 0, 0).total, 0)
        progress = c.TranslationProgress(450, 300, 6, 20, 1)
        self.assertLessEqual(progress.successful + progress.failed, progress.reserved)
        self.assertLessEqual(progress.reserved, progress.total)
        self.assertLessEqual(progress.in_flight,
                             progress.reserved - progress.successful - progress.failed)

    def test_man_block_unit_and_ordinal_relationship(self) -> None:
        doc = dto_examples()["ManDocument"]
        for block in doc.blocks:
            if block.unit is not None:
                self.assertEqual(block.id, block.unit.id)
                self.assertEqual(doc.translation_units[block.target_ordinal], block.unit)
        self.assertEqual(doc.blocks[0].source, "Use tar.\nPreserve files.")
        self.assertEqual(doc.blocks[0].indent, "  ")

    def test_context_allows_goal_without_file(self) -> None:
        context = c.SafeContext(None, None, None, "목록 보기", "filtered-hash")
        self.assertIsNone(context.file_path)
        self.assertIsNone(context.cursor_line)
        self.assertIsNone(context.snippet)
        self.assertEqual(context.goal, "목록 보기")
        self.assertEqual(c.SafeContext("main.py", 1, "print(1)", "목표", "hash").cursor_line, 1)

    def test_app_event_union_has_exact_nine_variants(self) -> None:
        expected = {c.TldrLoaded, c.ManLoaded, c.SuggestionsReady, c.TranslationUpdated,
                    c.ExplanationsReady, c.RecommendationsReady, c.Notice,
                    c.SourcesFinished, c.InitialWorkFinished}
        self.assertEqual(set(get_args(c.AppEvent)), expected)
        for event in expected:
            self.assertEqual(fields(event)[0].name, "token")


class ResultTests(unittest.TestCase):
    def test_default_is_successful_none(self) -> None:
        result = c.Result()
        self.assertIsNone(result.value)
        self.assertIsNone(result.error)
        self.assertEqual(result.warnings, ())
        self.assertTrue(result.is_ok)
        self.assertFalse(result.is_error)

    def test_success_factory_preserves_falsy_values(self) -> None:
        for value in (0, 0.0, False, "", (), None):
            with self.subTest(value=value):
                result = c.Result.success(value)
                self.assertIs(result.value, value)
                self.assertIsNone(result.error)
                self.assertTrue(result.is_ok)
                self.assertFalse(result.is_error)

    def test_success_factory_omitted_value_is_valid(self) -> None:
        self.assertEqual(c.Result.success(), c.Result(value=None))

    def test_generic_factory(self) -> None:
        result = c.Result[int].success(7)
        self.assertEqual(result.value, 7)
        self.assertTrue(result.is_ok)
        self.assertEqual(c.Result[int].failure(c.Failure("AUTH", "인증이 필요합니다")).error.code, "AUTH")

    def test_failure_factory_preserves_error_and_retryability(self) -> None:
        for retryable in (False, True):
            with self.subTest(retryable=retryable):
                issue = c.Failure("NETWORK", "연결할 수 없습니다", retryable)
                result = c.Result.failure(issue)
                self.assertIsNone(result.value)
                self.assertIs(result.error, issue)
                self.assertEqual(result.error.retryable, retryable)
                self.assertFalse(result.is_ok)
                self.assertTrue(result.is_error)

    def test_direct_construction_and_factories_agree(self) -> None:
        issue = c.Failure("NOT_FOUND", "문서가 없습니다")
        self.assertEqual(c.Result(value=0), c.Result.success(0))
        self.assertEqual(c.Result(error=issue), c.Result.failure(issue))

    def test_warnings_do_not_make_a_success_fail(self) -> None:
        warnings = (c.Failure("CACHE_INVALID", "손상된 캐시를 무시했습니다"),
                    c.Failure("CACHE_IO", "캐시를 기록할 수 없습니다"))
        result = c.Result.success((), warnings=warnings)
        self.assertTrue(result.is_ok)
        self.assertIs(result.warnings, warnings)
        self.assertIsNone(result.error)
        miss = c.Result.success(None, warnings=warnings)
        self.assertTrue(miss.is_ok)
        self.assertIsNone(miss.value)

    def test_failure_can_retain_warnings(self) -> None:
        warning = c.Failure("CACHE_IO", "캐시를 읽을 수 없습니다")
        issue = c.Failure("NETWORK", "연결할 수 없습니다", True)
        result = c.Result.failure(issue, warnings=(warning,))
        self.assertIs(result.error, issue)
        self.assertEqual(result.warnings, (warning,))

    def test_no_failure_can_carry_a_non_none_value(self) -> None:
        issue = c.Failure("INTERNAL", "작업을 완료할 수 없습니다")
        for value in (0, False, "", (), "data"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.Result(value=value, error=issue)

    def test_failure_factory_requires_a_failure(self) -> None:
        with self.assertRaises(TypeError):
            c.Result.failure()
        for error in (None, False, "NETWORK", {"code": "NETWORK"}):
            with self.subTest(error=error), self.assertRaises(TypeError):
                c.Result.failure(error)

    def test_invalid_direct_error_is_rejected(self) -> None:
        for error in (False, "NETWORK", {"code": "NETWORK"}):
            with self.subTest(error=error), self.assertRaises(TypeError):
                c.Result(error=error)

    def test_warning_collection_must_be_immutable_and_typed(self) -> None:
        issue = c.Failure("CACHE_IO", "캐시 오류")
        for warnings in ([issue], ("raw error",), None):
            with self.subTest(warnings=warnings), self.assertRaises(TypeError):
                c.Result.success(None, warnings=warnings)


# Each tuple specifies the exact public signature: positional arguments,
# keyword-only arguments, return annotation, and coroutine-vs-iterator behavior.
REQUIRED = inspect.Parameter.empty
PORT_METHODS = {
    c.DocumentPort: {
        "fetch_tldr": ([("command", str, REQUIRED)], [], c.Result[c.TldrPage], True),
        "fetch_man": ([("command", str, REQUIRED)], [], c.Result[c.ManDocument], True),
    },
    c.LookupPort: {
        "load_index": ([], [], c.Result[c.CommandIndex], True),
        "complete": ([("prefix", str, REQUIRED)], [("limit", int, 8)], c.Result[tuple[c.Completion, ...]], True),
        "suggest": ([("command", str, REQUIRED)], [("limit", int, 5), ("max_distance", int, 2)],
                    c.Result[tuple[c.Suggestion, ...]], True),
    },
    c.JsonStorePort: {
        "get": ([("namespace", c.CacheNamespace, REQUIRED), ("key", str, REQUIRED)], [], c.Result[c.JsonValue | None], True),
        "set": ([("namespace", c.CacheNamespace, REQUIRED), ("key", str, REQUIRED), ("value", c.JsonValue, REQUIRED)], [], c.Result[None], True),
    },
    c.HttpGetPort: {
        "get": ([("url", str, REQUIRED)], [("timeout", float, REQUIRED)], c.Result[c.HttpResponse], True),
    },
    c.ManRunnerPort: {
        "run": ([("command", str, REQUIRED)], [("timeout", float, REQUIRED)], c.Result[str], True),
    },
    c.TranslatorPort: {
        "translate": ([("items", tuple[str, ...], REQUIRED)], [("kind", c.TextKind, REQUIRED)], c.Result[tuple[str, ...]], True),
    },
    c.TranslationPort: {
        "translate_tldr": ([("page", c.TldrPage, REQUIRED)], [], AsyncIterator[c.TranslationUpdate], False),
        "open_man": ([("document", c.ManDocument, REQUIRED)], [], c.ManSessionPort, False),
    },
    c.ManSessionPort: {
        "updates": ([], [], AsyncIterator[c.TranslationUpdate], False),
        "advance": ([("last_visible_target", int, REQUIRED)], [], type(None), True),
        "retry": ([("unit_ids", tuple[str, ...], REQUIRED)], [], type(None), True),
        "aclose": ([], [], type(None), True),
    },
    c.ContextPort: {
        "collect": ([("goal", str, REQUIRED)], [], c.Result[c.SafeContext], True),
    },
    c.EnrichmentPort: {
        "explain": ([("page", c.TldrPage, REQUIRED)], [], c.Result[c.ExplanationSet], True),
        "recommend": ([("page", c.TldrPage, REQUIRED), ("context", c.SafeContext, REQUIRED)], [], c.Result[tuple[c.Recommendation, ...]], True),
    },
    c.ClipboardPort: {
        "copy": ([("text", str, REQUIRED)], [], c.Result[None], True),
    },
    c.AppControllerPort: {
        "begin_query": ([("command", str, REQUIRED), ("goal", str, "")], [("mode", Literal["tui", "text"], "tui")], c.Result[c.QueryToken], False),
        "events": ([("token", c.QueryToken, REQUIRED)], [], AsyncIterator[c.AppEvent], False),
        "autocomplete": ([("prefix", str, REQUIRED)], [("request_id", int, REQUIRED)], c.CompletionReply, True),
        "activate_man": ([("token", c.QueryToken, REQUIRED)], [], type(None), True),
        "advance_man": ([("token", c.QueryToken, REQUIRED)], [("last_visible_target", int, REQUIRED)], type(None), True),
        "retry_man": ([("token", c.QueryToken, REQUIRED)], [("unit_ids", tuple[str, ...], REQUIRED)], type(None), True),
        "close_query": ([("token", c.QueryToken, REQUIRED)], [], type(None), True),
        "aclose": ([], [], type(None), True),
    },
}


class ProtocolTests(unittest.TestCase):
    def test_exact_protocol_inventory(self) -> None:
        expected = {port.__name__ for port in PORT_METHODS}
        actual = {name for name, value in vars(c).items()
                  if isinstance(value, type) and value is not c.Protocol
                  and getattr(value, "_is_protocol", False)}
        self.assertEqual(actual, expected)
        self.assertEqual(get_type_hints(c.TranslatorPort), {"name": str})

    def test_exact_method_signatures_and_async_kinds(self) -> None:
        for port, methods in PORT_METHODS.items():
            public_methods = {name for name, value in vars(port).items()
                              if not name.startswith("_") and inspect.isfunction(value)}
            self.assertEqual(public_methods, set(methods))
            for method, (positional, keyword, returns, coroutine) in methods.items():
                with self.subTest(port=port.__name__, method=method):
                    function = getattr(port, method)
                    parameters = list(inspect.signature(function).parameters.values())
                    self.assertEqual(parameters[0].name, "self")
                    actual = [(p.name, p.kind, p.default) for p in parameters[1:]]
                    expected = [(name, inspect.Parameter.POSITIONAL_OR_KEYWORD, default)
                                for name, _, default in positional]
                    expected += [(name, inspect.Parameter.KEYWORD_ONLY, default)
                                 for name, _, default in keyword]
                    self.assertEqual(actual, expected)
                    hints = {name: annotation for name, annotation, _ in positional + keyword}
                    hints["return"] = returns
                    # get_type_hints expands recursive JsonValue references;
                    # inspect's one-level evaluation preserves the declared alias.
                    actual_hints = inspect.get_annotations(function, eval_str=True)
                    if actual_hints["return"] is None:
                        actual_hints["return"] = type(None)
                    self.assertEqual(actual_hints, hints)
                    get_type_hints(function)  # All forward references must resolve.
                    self.assertEqual(inspect.iscoroutinefunction(function), coroutine)

    def test_w1_fake_supports_calls_and_close_callback(self) -> None:
        async def exercise() -> None:
            fake = FakeCore()
            services = c.CoreServices(fake, fake, fake, fake.aclose)
            self.assertEqual((await services.documents.fetch_tldr("missing")).error.code, "NOT_FOUND")
            self.assertEqual((await services.documents.fetch_man("missing")).error.code, "MAN_UNAVAILABLE")
            self.assertEqual((await services.lookup.load_index()).value.commands, ())
            self.assertEqual((await services.lookup.complete("ta", limit=8)).value, ())
            self.assertEqual((await services.lookup.suggest("tra", limit=5, max_distance=2)).value, ())
            miss = await services.store.get("translations", "key")
            self.assertTrue(miss.is_ok)
            self.assertIsNone(miss.value)
            saved = await services.store.set("translations", "key", {"items": [None, True, 1, 1.5, "text"]})
            self.assertTrue(saved.is_ok)
            await services.aclose()
            self.assertEqual(fake.closed, 1)
        asyncio.run(exercise())

    def test_iterator_protocol_can_be_consumed_without_awaiting_iterator(self) -> None:
        class FakeTranslation:
            async def translate_tldr(self, page: c.TldrPage) -> AsyncIterator[c.TranslationUpdate]:
                yield c.TranslationUpdate(page.document_id, (), None)

        async def exercise() -> None:
            fake = FakeTranslation()
            page = dto_examples()["TldrPage"]
            updates = [update async for update in fake.translate_tldr(page)]
            self.assertEqual(updates, [c.TranslationUpdate("doc", (), None)])
        asyncio.run(exercise())

    def test_module_imports_only_the_standard_library(self) -> None:
        tree = ast.parse(Path(c.__file__).read_text(encoding="utf-8"))
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0)
                imports.add(node.module)
        self.assertLessEqual(imports, {
            "__future__", "collections.abc", "dataclasses", "datetime", "typing"})


if __name__ == "__main__":
    unittest.main()
