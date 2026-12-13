"""Contract-driven Textual UI. Service construction belongs to the CLI/controller."""

from __future__ import annotations

import asyncio

from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.theme import Theme
from textual.widgets import Input, Static, TabbedContent
from textual.worker import Worker

from .clipboard import SystemClipboard
from .contracts import (
    AppControllerPort, AppEvent, ClipboardPort, ExplanationsReady, ExplanationSet,
    Failure, InitialWorkFinished, ManDocument, ManLoaded, Notice, QueryToken,
    Recommendation, RecommendationsReady, SourcesFinished, SuggestionsReady,
    TldrLoaded, TldrPage, TranslationProgress, TranslationUpdated, UnitPatch,
)
from .widgets import (
    ActivityBar, AnchoredScroll, CommandChoice, DocumentTabs, ExampleCard, GoalScreen,
    ManBlockView, ManViewport, SearchInput, ShortcutBar, SourceBadge, SourceBar,
)


class TmanApp(App[None]):
    CSS_PATH = "styles.tcss"
    TITLE = "tman · 터미널 명령어 사용 예"
    AUTO_FOCUS = ""
    BINDINGS = [
        Binding("ctrl+c", "quit", "종료", priority=True),
        Binding("/", "focus_input", "검색"),
        Binding("f1", "focus_input", "검색", show=False),
        Binding("1", "examples", "사용 예"),
        Binding("2", "man", "man"),
        Binding("up", "move_selection(-1)", "이전", priority=True, show=False),
        Binding("down", "move_selection(1)", "다음", priority=True, show=False),
        Binding("enter", "activate_selection", "선택", priority=True, show=False),
        Binding("c", "copy", "복사"),
        Binding("o", "toggle_original", "원문"),
        Binding("g", "edit_goal", "목표"),
        Binding("r", "retry_man", "실패 재시도", show=False),
        Binding("q", "quit", "종료"),
    ]

    def __init__(self, *, controller: AppControllerPort, initial_command: str = "",
                 initial_goal: str = "", clipboard: ClipboardPort | None = None) -> None:
        super().__init__()
        self.controller = controller
        self.initial_command = initial_command
        self.goal = initial_goal
        self.clipboard_adapter = clipboard if clipboard is not None else SystemClipboard(
            terminal_copy=self._terminal_copy)
        self.active_token: QueryToken | None = None
        self.page: TldrPage | None = None
        self.man_document: ManDocument | None = None
        self.overlays: dict[str, dict[str, UnitPatch]] = {}
        self.explanations: ExplanationSet | None = None
        self.recommendations: tuple[Recommendation, ...] = ()
        self.show_original = False
        self.selected_card_id: str | None = None
        self.autocomplete_request_id = 0
        self.man_progress: TranslationProgress | None = None
        self.source_loading = {"tldr": False, "man": False}
        self.source_failures: dict[str, Failure] = {}
        self._cards: dict[str, ExampleCard] = {}
        self._man_blocks: dict[str, ManBlockView] = {}
        self._event_worker: Worker | None = None
        self._man_activated = False
        self._boundary_block_id: str | None = None
        self._closing = False
        self.register_theme(Theme(
            name="tokyo-night", primary="#7aa2f7", secondary="#bb9af7",
            accent="#7dcfff", foreground="#c0caf5", background="#1a1b26",
            surface="#16161e", panel="#24283b", success="#9ece6a",
            warning="#e0af68", error="#f7768e", dark=True,
        ))
        self.theme = "tokyo-night"

    def compose(self) -> ComposeResult:
        with Horizontal(id="search-row"):
            yield Static("❯ tman", id="brand", markup=False)
            yield SearchInput(self.initial_command, id="search-input")
        yield Static("→ 자동완성 수락 · ↓ 추천 목록", id="completion-hint", markup=False)
        yield SourceBar(id="source-bar")
        yield DocumentTabs(id="document-area")
        yield ShortcutBar()
        yield ActivityBar(id="activity-bar")

    def on_mount(self) -> None:
        self.query_one(SourceBar).reset()
        for selector in ("#page-description", "#more-info", "#easy-introduction",
                         "#recommendation-heading", "#man-boundary"):
            self.query_one(selector).display = False
        if self.initial_command.strip():
            self.load_command(self.initial_command)
        else:
            self._show_initial_choices()
            self.action_focus_input()

    @work(group="initial-choices", exclusive=True)
    async def _show_initial_choices(self) -> None:
        await self.query_one("#suggestion-list").mount(
            *(CommandChoice(command) for command in ("tar", "ls", "git", "curl")))

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "quit":
            return True  # q is consumed by Inputs; Ctrl+C is the priority exit binding.
        if isinstance(self.focused, Input):
            return False
        if action in {"move_selection", "activate_selection", "copy"}:
            return self.query_one(TabbedContent).active == "tab-tldr"
        return True

    def _terminal_copy(self, text: str) -> bool:
        if self.is_headless or not self.is_running:
            return False
        self.copy_to_clipboard(text)
        return True

    @property
    def activity(self) -> ActivityBar:
        return self.query_one(ActivityBar)

    def _notice(self, issue: Failure) -> None:
        kind = "warning" if issue.retryable else "error"
        self.activity.set_status(issue.message, kind=kind)

    def _show_warnings(self, warnings: tuple[Failure, ...]) -> None:
        if warnings:
            self._notice(warnings[0])

    def load_command(self, command: str, goal: str | None = None) -> None:
        """Issue a query synchronously so no events race token registration."""
        requested_goal = self.goal if goal is None else goal
        result = self.controller.begin_query(command.strip(), requested_goal, mode="tui")
        if result.error is not None:
            self._notice(result.error)
            return  # Invalid input must leave the current document/token intact.
        token = result.value
        if token is None:
            self._notice(Failure("INTERNAL", "검색을 시작하지 못했어요."))
            return
        previous = self.active_token
        self.active_token = token
        self.goal = requested_goal
        self.autocomplete_request_id += 1
        self.query_one(SearchInput).set_completion("", None)
        self.query_one("#completion-hint", Static).update(Text("→ 자동완성 수락 · ↓ 예제 선택"))
        if self._event_worker is not None:
            self._event_worker.cancel()
        if previous is not None:
            self._close_previous(previous)
        self._event_worker = self._consume(token)

    @work(group="close-query", exit_on_error=False)
    async def _close_previous(self, token: QueryToken) -> None:
        try:
            await self.controller.close_query(token)
        except Exception:
            pass

    @work(group="query", exclusive=True, exit_on_error=False)
    async def _consume(self, token: QueryToken) -> None:
        try:
            await self._reset_query(token)
            if token != self.active_token:
                return
            async for event in self.controller.events(token):
                if token == self.active_token:
                    await self.apply_event(event)
        except asyncio.CancelledError:
            raise
        except Exception:
            if token == self.active_token and not self._closing:
                self.source_loading = {"tldr": False, "man": False}
                issue = Failure("INTERNAL", "화면을 불러오지 못했어요. 다시 검색해 주세요.", True)
                self._notice(issue)
                for selector in ("#page-status", "#man-status"):
                    status = self.query_one(selector, Static)
                    status.update(Text(issue.message))
                    status.display = True

    async def _reset_query(self, token: QueryToken) -> None:
        if token != self.active_token:
            return
        self.page = None
        self.man_document = None
        self.overlays.clear()
        self.explanations = None
        self.recommendations = ()
        self.selected_card_id = None
        self._cards.clear()
        self._man_blocks.clear()
        self._boundary_block_id = None
        self._man_activated = False
        self.man_progress = None
        self.source_loading = {"tldr": True, "man": True}
        self.source_failures.clear()
        self.query_one(SourceBar).reset(token.command)
        tabs = self.query_one(TabbedContent)
        tabs.get_tab("tab-tldr").label = "사용 예 0"
        self.activity.clear_progress()
        self.activity.set_status(f"'{token.command}' 문서 조회 중…")
        for selector in ("#recommendations", "#example-cards", "#suggestion-list", "#man-blocks"):
            await self.query_one(selector).remove_children()
        if token != self.active_token:
            return
        for selector in ("#page-description", "#more-info", "#easy-introduction",
                         "#recommendation-heading", "#man-boundary"):
            self.query_one(selector).display = False
        for selector, label in (("#page-status", "tldr"), ("#man-status", "man")):
            widget = self.query_one(selector, Static)
            widget.update(Text(f"'{token.command}' {label} 조회 중…"))
            widget.display = True
        viewport = self.query_one(ManViewport)
        viewport.document_id = None
        self.query_one(AnchoredScroll).scroll_home(animate=False)
        viewport.scroll_home(animate=False)
        if tabs.active == "tab-man":
            self._activate_man(token)

    async def apply_event(self, event: AppEvent) -> None:
        """Apply one DTO event; also useful for deterministic controller/pilot tests."""
        if event.token != self.active_token:
            return
        if isinstance(event, TldrLoaded):
            self.source_loading["tldr"] = False
            if event.result.error is not None:
                self.source_failures["tldr"] = event.result.error
                self.query_one("#page-status", Static).update(Text(event.result.error.message))
                self.query_one("#page-status").display = True
                self._notice(event.result.error)
            elif event.result.value is not None:
                await self._show_page(event.result.value)
            self._show_warnings(event.result.warnings)
        elif isinstance(event, ManLoaded):
            self.source_loading["man"] = False
            if event.result.error is not None:
                self.source_failures["man"] = event.result.error
                self.query_one("#man-status", Static).update(Text(event.result.error.message))
                self.query_one("#man-status").display = True
            elif event.result.value is not None:
                await self._show_man(event.result.value)
            self._show_warnings(event.result.warnings)
        elif isinstance(event, TranslationUpdated):
            self._apply_translation(event)
        elif isinstance(event, ExplanationsReady):
            value = event.result.value
            if (event.result.error is None and value is not None and self.page is not None
                    and value.document_id == self.page.document_id):
                self.explanations = value
                self._refresh_explanations()
            elif event.result.error is not None:
                self._notice(event.result.error)
        elif isinstance(event, RecommendationsReady):
            if event.result.error is not None:
                self._notice(event.result.error)
            else:
                await self._show_recommendations((event.result.value or ())[:3])
        elif isinstance(event, SuggestionsReady):
            if event.result.error is None and not self.page:
                container = self.query_one("#suggestion-list")
                await container.remove_children()
                await container.mount(*(CommandChoice(item.command, hint="이 명령어를 찾으셨나요?")
                                        for item in (event.result.value or ())[:5]))
                self._ensure_selection()
        elif isinstance(event, Notice):
            self._notice(event.issue)
        elif isinstance(event, SourcesFinished):
            self.source_loading = {"tldr": False, "man": False}
            if not self.source_failures:
                self.activity.set_status("원문을 불러왔어요. 번역과 추천은 준비되는 대로 표시해요.")
        elif isinstance(event, InitialWorkFinished):
            if not self.source_failures:
                self.activity.set_status("문서가 준비됐어요. ↑↓로 예제를 고르고 c로 복사하세요.")

    async def _show_page(self, page: TldrPage) -> None:
        self.page = page
        self.overlays.setdefault(page.document_id, {})
        self.query_one(SourceBar).set_page(page)
        self.query_one(TabbedContent).get_tab("tab-tldr").label = f"사용 예 {len(page.examples)}"
        status = self.query_one("#page-status", Static)
        status.update(Text("등록된 사용 예가 없어요."))
        status.display = not page.examples
        self._refresh_page_text()
        info = self.query_one("#more-info", Static)
        links = Text()
        for index, url in enumerate(page.more_info_urls):
            if index:
                links.append("\n")
            links.append(f"더 보기 · {url}")
        info.update(links)
        info.display = bool(page.more_info_urls)
        await self.query_one("#suggestion-list").remove_children()
        container = self.query_one("#example-cards")
        await container.remove_children()
        cards = [ExampleCard(example.id, example.description.source, example.command)
                 for example in page.examples]
        self._cards.update((card.card_id, card) for card in cards)
        if cards:
            await container.mount(*cards)
        self._refresh_badges()
        self._ensure_selection()

    async def _show_man(self, document: ManDocument) -> None:
        self.man_document = document
        self.overlays.setdefault(document.document_id, {})
        self.query_one("#source-man", SourceBadge).display = True
        self.query_one("#man-status").display = False
        views = [ManBlockView(block) for block in document.blocks]
        self._man_blocks = {view.block.id: view for view in views}
        container = self.query_one("#man-blocks")
        await container.remove_children()
        if views:
            await container.mount(*views)
        else:
            self.query_one("#man-status", Static).update(Text("이 man 설명서는 비어 있어요."))
            self.query_one("#man-status").display = True
        viewport = self.query_one(ManViewport)
        viewport.document_id = document.document_id
        self.call_after_refresh(viewport.report_visible)

    def _translated_text(self, document_id: str, unit_id: str, source: str) -> str:
        if self.show_original:
            return source
        patch = self.overlays.get(document_id, {}).get(unit_id)
        if (patch is not None and patch.state in {"cached", "translated"}
                and patch.error is None and patch.text):
            return patch.text
        return source

    def _refresh_page_text(self) -> None:
        if self.page is None:
            return
        page = self.page
        description = self.query_one("#page-description", Static)
        description.update(Text("\n".join(self._translated_text(page.document_id, unit.id, unit.source)
                                            for unit in page.descriptions)))
        description.display = bool(page.descriptions)
        for example in page.examples:
            card = self._cards.get(example.id)
            if card and card.is_mounted:
                card.set_title(self._translated_text(page.document_id, example.description.id,
                                                     example.description.source))

    def _refresh_badges(self) -> None:
        if self.page is None:
            return
        units = (*self.page.descriptions, *(item.description for item in self.page.examples))
        patches = self.overlays.get(self.page.document_id, {})
        successful = sum(1 for unit in units if (patch := patches.get(unit.id)) is not None
                         and patch.state in {"cached", "translated"}
                         and patch.error is None and bool(patch.text))
        self.query_one(SourceBar).set_translation(successful, len(units), self.show_original)

    def _apply_translation(self, event: TranslationUpdated) -> None:
        update = event.update
        is_page = self.page is not None and update.document_id == self.page.document_id
        is_man = self.man_document is not None and update.document_id == self.man_document.document_id
        if not is_page and not is_man:
            return
        if is_page:
            assert self.page is not None
            ids = {unit.id for unit in self.page.descriptions}
            ids.update(item.description.id for item in self.page.examples)
        else:
            assert self.man_document is not None
            ids = {unit.id for unit in self.man_document.translation_units}
        overlay = self.overlays.setdefault(update.document_id, {})
        for patch in update.patches:
            if patch.unit_id in ids:
                overlay[patch.unit_id] = patch
        viewport = self.query_one("#tldr-container", AnchoredScroll) if is_page else self.query_one(ManViewport)
        anchor = viewport.capture_anchor()
        if is_man and update.progress is not None:
            self.man_progress = update.progress
            self.activity.set_progress(update.progress)
            self._refresh_man_boundary()
        if self.show_original:
            self._refresh_badges()
            self.call_after_refresh(viewport.restore_anchor, anchor)
            return
        if is_page:
            self._refresh_page_text()
            self._refresh_badges()
        else:
            for patch in update.patches:
                block = self._man_blocks.get(patch.unit_id)
                if block is not None:
                    block.set_text(self._translated_text(update.document_id, patch.unit_id,
                                                         block.block.source))
        self.call_after_refresh(viewport.restore_anchor, anchor)
        if is_man:
            self.call_after_refresh(self.query_one(ManViewport).report_visible)

    def _refresh_man_boundary(self) -> None:
        progress = self.man_progress
        widget = self.query_one("#man-boundary", Static)
        if progress is None:
            widget.display = False
            return
        if self._boundary_block_id is not None and (previous := self._man_blocks.get(self._boundary_block_id)):
            previous.set_boundary("")
        self._boundary_block_id = None
        if progress.total > progress.reserved:
            text = f"나머지 {progress.total - progress.reserved}문단은 아래로 읽으면 번역해요."
            if self.man_document is not None:
                for block in self.man_document.blocks:
                    if block.target_ordinal == progress.reserved:
                        self._boundary_block_id = block.id
                        self._man_blocks[block.id].set_boundary("─ 여기부터는 원문이에요. 가까이 읽으면 번역해요. ─")
                        break
        elif progress.failed:
            text = f"{progress.failed}문단은 원문으로 표시해요. r 키로 다시 시도할 수 있어요."
        elif progress.successful < progress.total:
            text = "번역을 기다리는 부분은 원문으로 표시해요."
        else:
            text = ""
        widget.update(Text(text))
        widget.display = bool(text)

    def _refresh_explanations(self) -> None:
        scroll = self.query_one("#tldr-container", AnchoredScroll)
        anchor = scroll.capture_anchor()
        intro = self.query_one("#easy-introduction", Static)
        visible = self.explanations is not None and not self.show_original
        intro.update(Text(self.explanations.introduction if visible else ""))
        intro.display = visible and bool(self.explanations.introduction)
        notes = {note.example_id: note.text for note in self.explanations.examples} if visible else {}
        if self.page is not None:
            for example in self.page.examples:
                if card := self._cards.get(example.id):
                    card.set_note(notes.get(example.id, ""))
        self.call_after_refresh(scroll.restore_anchor, anchor)

    async def _show_recommendations(self, recommendations: tuple[Recommendation, ...]) -> None:
        self.recommendations = recommendations
        scroll = self.query_one("#tldr-container", AnchoredScroll)
        anchor = scroll.capture_anchor()
        container = self.query_one("#recommendations")
        for card in container.query(ExampleCard):
            self._cards.pop(card.card_id, None)
        await container.remove_children()
        cards = [ExampleCard(f"recommendation:{item.id}", f"★ {item.title}", item.command,
                             recommendation=True, note=item.description) for item in recommendations]
        if cards:
            await container.mount(*cards)
        self._cards.update((card.card_id, card) for card in cards)
        self.query_one("#recommendation-heading").display = bool(cards)
        self._ensure_selection()
        self.call_after_refresh(scroll.restore_anchor, anchor)

    def _selectables(self) -> list[ExampleCard | CommandChoice]:
        return [widget for widget in self.query(".selectable")
                if isinstance(widget, (ExampleCard, CommandChoice)) and widget.display]

    def _ensure_selection(self) -> None:
        choices = self._selectables()
        if not choices:
            self.selected_card_id = None
            return
        selected = next((item for item in choices if item.card_id == self.selected_card_id), choices[0])
        self._select(selected)

    def _select(self, item: ExampleCard | CommandChoice, *, focus: bool = False) -> None:
        self.selected_card_id = item.card_id
        for widget in self._selectables():
            widget.set_class(widget is item, "selected")
        if focus:
            item.focus(scroll_visible=False)
            item.scroll_visible(animate=False)

    @on(ExampleCard.Selected)
    def _card_selected(self, message: ExampleCard.Selected) -> None:
        if message.card.is_mounted and message.card in self._selectables():
            self._select(message.card)

    @on(CommandChoice.Selected)
    def _choice_selected(self, message: CommandChoice.Selected) -> None:
        if message.choice.is_mounted and message.choice in self._selectables():
            self._select(message.choice)

    @on(CommandChoice.Chosen)
    def _choice_chosen(self, message: CommandChoice.Chosen) -> None:
        self.query_one(SearchInput).value = message.command
        self.set_focus(None)
        self.load_command(message.command)

    @on(ExampleCard.CopyRequested)
    def _card_copy(self, message: ExampleCard.CopyRequested) -> None:
        self._select(message.card)
        self.action_copy()

    @on(SearchInput.BrowseRequested)
    def _browse(self) -> None:
        self.query_one(TabbedContent).active = "tab-tldr"
        choices = self._selectables()
        if choices:
            self._select(next((item for item in choices if item.card_id == self.selected_card_id),
                              choices[0]), focus=True)
        else:
            self.set_focus(None)

    @on(Input.Changed, "#search-input")
    def _search_changed(self, event: Input.Changed) -> None:
        self.autocomplete_request_id += 1
        request_id = self.autocomplete_request_id
        search = self.query_one(SearchInput)
        search.set_completion(event.value, None)
        self.query_one("#completion-hint", Static).update(Text("→ 자동완성 수락 · ↓ 예제 선택"))
        self._autocomplete(event.value, request_id)

    @work(group="completion", exclusive=True, exit_on_error=False)
    async def _autocomplete(self, prefix: str, request_id: int) -> None:
        if not prefix.strip():
            return
        try:
            reply = await self.controller.autocomplete(prefix, request_id=request_id)
        except Exception:
            return
        search = self.query_one(SearchInput)
        if (reply.request_id != self.autocomplete_request_id or reply.prefix != search.value
                or reply.request_id != request_id or reply.prefix != prefix):
            return
        if reply.result.error is not None:
            self._show_warnings(reply.result.warnings)
            return
        items = [item.command for item in (reply.result.value or ())
                 if item.command.startswith(prefix) and item.command != prefix]
        search.set_completion(prefix, items[0] if items else None)
        if items:
            hint = Text(f"→ {items[0]}", style="#7dcfff")
            if len(items) > 1:
                hint.append("   " + " · ".join(items[1:]), style="#a9b1d6")
            self.query_one("#completion-hint", Static).update(hint)
        self._show_warnings(reply.result.warnings)

    @on(Input.Submitted, "#search-input")
    def _search_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if event.value.strip():
            self.set_focus(None)
            self.load_command(event.value)

    def action_focus_input(self) -> None:
        self.query_one(SearchInput).focus()

    def action_examples(self) -> None:
        self.query_one(TabbedContent).active = "tab-tldr"

    def action_man(self) -> None:
        self.query_one(TabbedContent).active = "tab-man"

    @on(TabbedContent.TabActivated, "#document-tabs")
    def _tab_activated(self, event: TabbedContent.TabActivated) -> None:
        if event.pane.id == "tab-man":
            viewport = self.query_one(ManViewport)
            viewport.focus()
            if self.active_token is not None:
                self._activate_man(self.active_token)
            self.call_after_refresh(viewport.report_visible)

    @work(group="man-activate", exit_on_error=False)
    async def _activate_man(self, token: QueryToken) -> None:
        if token != self.active_token or self._man_activated:
            return
        self._man_activated = True
        try:
            await self.controller.activate_man(token)
        except Exception:
            if token == self.active_token:
                self._man_activated = False
                self._notice(Failure("INTERNAL", "man 번역을 시작하지 못했어요.", True))

    @on(ManViewport.VisibleTarget)
    def _man_visible(self, message: ManViewport.VisibleTarget) -> None:
        if (self.active_token is not None and self.man_document is not None
                and message.document_id == self.man_document.document_id
                and self.query_one(TabbedContent).active == "tab-man"):
            self._advance_man(self.active_token, message.ordinal)

    @work(group="man-scroll", exclusive=True, exit_on_error=False)
    async def _advance_man(self, token: QueryToken, ordinal: int) -> None:
        try:
            await self.controller.advance_man(token, last_visible_target=ordinal)
        except Exception:
            if token == self.active_token:
                self._notice(Failure("INTERNAL", "추가 man 번역을 요청하지 못했어요.", True))

    @work(group="man-retry", exclusive=True, exit_on_error=False)
    async def action_retry_man(self) -> None:
        token, document = self.active_token, self.man_document
        if token is None or document is None:
            return
        failed = tuple(unit_id for unit_id, patch in self.overlays.get(document.document_id, {}).items()
                       if patch.state == "failed")
        if not failed:
            return
        try:
            await self.controller.retry_man(token, unit_ids=failed)
        except Exception:
            if token == self.active_token:
                self._notice(Failure("INTERNAL", "man 번역을 다시 요청하지 못했어요.", True))

    def action_move_selection(self, direction: int) -> None:
        choices = self._selectables()
        if not choices:
            return
        index = next((i for i, item in enumerate(choices) if item.card_id == self.selected_card_id),
                     -1 if direction > 0 else len(choices))
        self._select(choices[max(0, min(len(choices) - 1, index + direction))], focus=True)

    def action_activate_selection(self) -> None:
        item = next((item for item in self._selectables() if item.card_id == self.selected_card_id), None)
        if isinstance(item, CommandChoice):
            item.action_choose()
        elif isinstance(item, ExampleCard):
            self.action_copy()

    @work(group="clipboard", exclusive=True, exit_on_error=False)
    async def action_copy(self) -> None:
        item = next((item for item in self._selectables() if item.card_id == self.selected_card_id), None)
        if not isinstance(item, ExampleCard):
            self.activity.set_status("복사할 사용 예를 먼저 선택해 주세요.")
            return
        token = self.active_token
        try:
            result = await self.clipboard_adapter.copy(item.command.copy)
        except Exception:
            result = None
        if token != self.active_token:
            return
        if result is None or result.error is not None:
            self._notice(result.error if result is not None else Failure(
                "COPY_FAILED", "클립보드에 복사하지 못했어요.", True))
            return
        message = ("터미널에 복사를 요청했어요." if isinstance(self.clipboard_adapter, SystemClipboard)
                   and self.clipboard_adapter.last_method == "terminal" else "복사했어요.")
        self.activity.set_status(message, kind="success")

    def action_toggle_original(self) -> None:
        self.show_original = not self.show_original
        tldr_scroll = self.query_one("#tldr-container", AnchoredScroll)
        man_scroll = self.query_one(ManViewport)
        tldr_anchor, man_anchor = tldr_scroll.capture_anchor(), man_scroll.capture_anchor()
        self._refresh_page_text()
        self._refresh_badges()
        self._refresh_explanations()
        if self.man_document is not None:
            for block in self.man_document.blocks:
                widget = self._man_blocks.get(block.id)
                if widget is not None:
                    widget.set_text(self._translated_text(self.man_document.document_id,
                                                         block.id, block.source))
        self.call_after_refresh(tldr_scroll.restore_anchor, tldr_anchor)
        self.call_after_refresh(man_scroll.restore_anchor, man_anchor)
        self.activity.set_status("원문을 표시해요." if self.show_original else "번역이 있으면 한국어로 표시해요.")

    def action_edit_goal(self) -> None:
        if self.active_token is None:
            self.activity.set_status("명령어를 먼저 검색한 뒤 목표를 입력해 주세요.")
            return
        self.push_screen(GoalScreen(self.goal), self._goal_submitted)

    def _goal_submitted(self, goal: str | None) -> None:
        if goal is not None and self.active_token is not None:
            self.load_command(self.active_token.command, goal)

    async def on_unmount(self) -> None:
        self._closing = True
        self.active_token = None
        self.autocomplete_request_id += 1
        if self._event_worker is not None:
            self._event_worker.cancel()
        try:
            await self.controller.aclose()
        except Exception:
            pass
