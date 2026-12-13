"""Token-scoped asynchronous orchestration using only the shared ports/DTOs."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
import re
import logging
from typing import Literal

from .contracts import (
    AppEvent, CompletionReply, ContextPort, CoreServices, EnrichmentPort,
    ExplanationsReady, Failure, InitialWorkFinished, ManDocument, ManLoaded,
    Notice, QueryToken, RecommendationsReady, Result, SourcesFinished,
    SuggestionsReady, TldrLoaded, TldrPage, TranslationPort, TranslationUpdated,
)
from .privacy import redact, safe_context, sanitize_context

_END = object()
_COMMAND = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*", re.ASCII)


def normalize_input(command: str) -> Result[str]:
    if not isinstance(command, str):
        return Result.failure(Failure("INVALID_COMMAND", "명령 이름을 확인해 주세요"))
    value = command.strip()
    if not _COMMAND.fullmatch(value) or ".." in value:
        return Result.failure(Failure("INVALID_COMMAND", "명령 이름만 입력해 주세요"))
    return Result.success(value.lower())


@dataclass(slots=True)
class _Query:
    token: QueryToken
    goal: str
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    tasks: set[asyncio.Task] = field(default_factory=set)
    initial_jobs: list[asyncio.Task] = field(default_factory=list)
    consuming: bool = False
    closed: bool = False
    sources_finished: bool = False
    initial_finished: bool = False
    man_active: bool = False
    document: ManDocument | None = None
    session: object | None = None
    session_closed: bool = False
    missing_key_noticed: bool = False
    closing: asyncio.Task | None = None


class TmanController:
    def __init__(self, *, core: CoreServices, translation: TranslationPort | None,
                 context: ContextPort | None, enrichment: EnrichmentPort | None) -> None:
        self.core = core
        self.translation = translation
        self.context = context
        self.enrichment = enrichment
        # The composition root binds every LLM feature to this one limiter.
        self.llm_limiter = asyncio.Semaphore(6)
        self._generation = 0
        self.active_token: QueryToken | None = None
        self._queries: dict[QueryToken, _Query] = {}
        self._closed = False
        self._closing: asyncio.Task | None = None

    def _active(self, state: _Query) -> bool:
        return not state.closed and not self._closed and state.token == self.active_token

    def _emit(self, state: _Query, event: AppEvent) -> None:
        if self._active(state):
            state.queue.put_nowait(event)

    def _notice(self, state: _Query, issue: Failure) -> None:
        self._emit(state, Notice(state.token, Failure(issue.code, redact(issue.message), issue.retryable)))

    def _warnings(self, state: _Query, result: Result) -> None:
        for issue in result.warnings:
            self._notice(state, issue)

    def _missing_key(self, state: _Query) -> None:
        if not state.missing_key_noticed:
            state.missing_key_noticed = True
            self._notice(state, Failure("AUTH", "번역·설명·추천을 사용하려면 OPENAI_API_KEY 필요"))

    @staticmethod
    def _spawn(state: _Query, coroutine) -> asyncio.Task:
        task = asyncio.create_task(coroutine)
        state.tasks.add(task)
        task.add_done_callback(state.tasks.discard)
        return task

    def begin_query(self, command: str, goal: str = "", *,
                    mode: Literal["tui", "text"] = "tui") -> Result[QueryToken]:
        normalized = normalize_input(command)
        if normalized.error is not None:
            return Result.failure(normalized.error)
        if self._closed:
            return Result.failure(Failure("INTERNAL", "종료된 컨트롤러입니다"))
        if mode not in ("tui", "text"):
            return Result.failure(Failure("INVALID_COMMAND", "조회 모드를 확인해 주세요"))
        try:
            goal = safe_context(goal=goal).goal
        except Exception:
            return Result.failure(Failure("CONTEXT_REDACTED", "목표를 안전하게 처리할 수 없습니다"))
        self._generation += 1
        token = QueryToken(self._generation, normalized.value, mode)
        previous = self._queries.get(self.active_token)
        self.active_token = token
        self._queries[token] = _Query(token, goal)
        if previous is not None:
            for task in tuple(previous.tasks):
                task.cancel()
            previous.queue.put_nowait(_END)
        return Result.success(token)

    async def events(self, token: QueryToken) -> AsyncIterator[AppEvent]:
        state = self._queries.get(token)
        if state is None or not self._active(state):
            return
        if state.consuming:
            raise RuntimeError("query events supports one consumer")
        state.consuming = True
        self._spawn(state, self._run_initial(state))
        try:
            while self._active(state):
                event = await state.queue.get()
                if event is _END or not self._active(state):
                    return
                yield event
        finally:
            await self.close_query(token)

    async def _result(self, awaitable, expected=None) -> Result:
        try:
            result = await awaitable
            if not isinstance(result, Result):
                raise TypeError
            if result.error is not None:
                return Result.failure(Failure(result.error.code, redact(result.error.message), result.error.retryable),
                                      warnings=result.warnings)
            if expected is not None and not isinstance(result.value, expected):
                raise TypeError
            return result
        except asyncio.CancelledError:
            raise
        except Exception:
            return Result.failure(Failure("INTERNAL", "작업을 완료할 수 없습니다"))

    async def _run_initial(self, state: _Query) -> None:
        try:
            jobs = [self._spawn(state, self._tldr(state))]
            if state.token.mode == "tui":
                jobs.append(self._spawn(state, self._man(state)))
            await asyncio.gather(*jobs)
            state.sources_finished = True
            self._emit(state, SourcesFinished(state.token))
            if state.initial_jobs:
                await asyncio.gather(*state.initial_jobs)
        except asyncio.CancelledError:
            raise
        except Exception:
            self._notice(state, Failure("INTERNAL", "초기 조회를 완료할 수 없습니다"))
        finally:
            if not state.sources_finished:
                state.sources_finished = True
                self._emit(state, SourcesFinished(state.token))
            state.initial_finished = True
            self._emit(state, InitialWorkFinished(state.token))

    async def _tldr(self, state: _Query) -> None:
        result = await self._result(self.core.documents.fetch_tldr(state.token.command), TldrPage)
        self._emit(state, TldrLoaded(state.token, result))
        self._warnings(state, result)
        if not self._active(state):
            return
        if result.error is not None:
            if result.error.code == "NOT_FOUND":
                state.initial_jobs.append(self._spawn(state, self._suggestions(state)))
            return
        page = result.value
        if self.translation is not None and page.source.language != "ko":
            state.initial_jobs.append(self._spawn(state, self._translate_tldr(state, page)))
        elif self.translation is None and page.source.language != "ko":
            self._missing_key(state)
        if self.enrichment is not None:
            state.initial_jobs.append(self._spawn(state, self._explain(state, page)))
            state.initial_jobs.append(self._spawn(state, self._recommend(state, page)))
        elif state.goal:
            self._missing_key(state)

    async def _man(self, state: _Query) -> None:
        result = await self._result(self.core.documents.fetch_man(state.token.command), ManDocument)
        if self._active(state) and result.error is None:
            state.document = result.value
        self._emit(state, ManLoaded(state.token, result))
        self._warnings(state, result)
        if self._active(state) and state.man_active:
            self._start_man(state)

    async def _suggestions(self, state: _Query) -> None:
        result = await self._result(self.core.lookup.suggest(state.token.command, limit=5, max_distance=2), tuple)
        self._emit(state, SuggestionsReady(state.token, result))
        self._warnings(state, result)

    async def _translate_tldr(self, state: _Query, page: TldrPage) -> None:
        known = {unit.id for unit in page.descriptions} | {example.description.id for example in page.examples}
        try:
            async for update in self.translation.translate_tldr(page):
                if not self._active(state):
                    return
                if update.document_id == page.document_id and all(patch.unit_id in known for patch in update.patches):
                    self._emit(state, TranslationUpdated(state.token, update))
        except asyncio.CancelledError:
            raise
        except Exception:
            self._notice(state, Failure("INTERNAL", "사용 예 번역을 완료할 수 없습니다"))

    async def _explain(self, state: _Query, page: TldrPage) -> None:
        result = await self._result(self.enrichment.explain(page))
        self._emit(state, ExplanationsReady(state.token, result))
        self._warnings(state, result)

    async def _recommend(self, state: _Query, page: TldrPage) -> None:
        context = safe_context(goal=state.goal)
        if self.context is not None:
            result = await self._result(self.context.collect(state.goal))
            self._warnings(state, result)
            if result.error is not None:
                self._notice(state, result.error)
            else:
                try:
                    context = sanitize_context(result.value)
                except Exception:
                    self._notice(state, Failure("CONTEXT_REDACTED", "파일 맥락 없이 진행합니다"))
        if not self._active(state) or (not context.goal and context.file_path is None):
            return
        result = await self._result(self.enrichment.recommend(page, context), tuple)
        self._emit(state, RecommendationsReady(state.token, result))
        self._warnings(state, result)

    async def autocomplete(self, prefix: str, *, request_id: int) -> CompletionReply:
        if self._closed:
            return CompletionReply(request_id, prefix, Result.failure(Failure("INTERNAL", "종료된 컨트롤러입니다")))
        result = await self._result(self.core.lookup.complete(prefix, limit=8), tuple)
        return CompletionReply(request_id, prefix, result)

    def _start_man(self, state: _Query) -> None:
        if (not self._active(state) or state.token.mode != "tui" or state.session is not None
                or state.document is None):
            return
        if self.translation is None:
            self._missing_key(state)
            return
        try:
            state.session = self.translation.open_man(state.document)
            self._spawn(state, self._man_updates(state))
        except Exception:
            self._notice(state, Failure("INTERNAL", "man 번역을 시작할 수 없습니다"))

    async def _man_updates(self, state: _Query) -> None:
        known = {unit.id for unit in state.document.translation_units}
        try:
            async for update in state.session.updates():
                if not self._active(state):
                    return
                if (update.document_id == state.document.document_id and update.progress is not None
                        and all(patch.unit_id in known for patch in update.patches)):
                    self._emit(state, TranslationUpdated(state.token, update))
        except asyncio.CancelledError:
            raise
        except Exception:
            self._notice(state, Failure("INTERNAL", "man 번역을 완료할 수 없습니다"))
        finally:
            await self._close_session(state)

    async def activate_man(self, token: QueryToken) -> None:
        state = self._queries.get(token)
        if state is not None and self._active(state) and token.mode == "tui":
            state.man_active = True
            self._start_man(state)

    async def advance_man(self, token: QueryToken, *, last_visible_target: int) -> None:
        state = self._queries.get(token)
        if state is not None and self._active(state) and state.session is not None and not state.session_closed:
            await self._session_call(state, state.session.advance(last_visible_target))

    async def retry_man(self, token: QueryToken, *, unit_ids: tuple[str, ...]) -> None:
        state = self._queries.get(token)
        if state is not None and self._active(state) and state.session is not None and not state.session_closed:
            await self._session_call(state, state.session.retry(unit_ids))

    async def _session_call(self, state: _Query, awaitable) -> None:
        try:
            await awaitable
        except asyncio.CancelledError:
            raise
        except Exception:
            self._notice(state, Failure("INTERNAL", "man 번역 요청을 처리할 수 없습니다"))

    async def _close_session(self, state: _Query) -> None:
        if state.session is not None and not state.session_closed:
            state.session_closed = True
            try:
                await state.session.aclose()
            except Exception:
                pass  # Closing is best effort; never expose an unfiltered exception.

    async def close_query(self, token: QueryToken) -> None:
        state = self._queries.get(token)
        if state is None:
            return
        if state.closing is None:
            state.closed = True
            if self.active_token == token:
                self.active_token = None
            state.queue.put_nowait(_END)
            state.closing = asyncio.create_task(self._close_state(state))
        await asyncio.shield(state.closing)

    async def _close_state(self, state: _Query) -> None:
        tasks = [task for task in tuple(state.tasks) if task is not asyncio.current_task()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        await self._close_session(state)
        self._queries.pop(state.token, None)

    async def _close_all(self) -> None:
        self._closed = True
        await asyncio.gather(*(self.close_query(token) for token in tuple(self._queries)))
        seen = set()
        try:
            for resource in (self.translation, self.context, self.enrichment):
                if resource is None or id(resource) in seen:
                    continue
                seen.add(id(resource))
                closer = getattr(resource, "aclose", None)
                if closer is not None:
                    try:
                        await closer()
                    except Exception:
                        pass
        finally:
            try:
                await self.core.aclose()
            except Exception:
                logging.getLogger(__name__).warning("Core resource cleanup failed")

    async def aclose(self) -> None:
        if self._closing is None:
            self._closing = asyncio.create_task(self._close_all())
        await asyncio.shield(self._closing)


AppController = TmanController
