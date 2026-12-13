"""Textual presentation components consuming contract DTOs, never parsers."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, ProgressBar, Static, TabbedContent, TabPane

from .contracts import CommandText, ManBlock, TldrPage, TranslationProgress


def dom_id(prefix: str, identity: str) -> str:
    """DTO IDs may contain colons/URLs; retain a stable, selector-safe DOM ID."""
    return f"{prefix}-{sha256(identity.encode()).hexdigest()[:24]}"


def command_text(command: CommandText) -> Text:
    text = Text("$ ", style="#565f89")
    text.append(command.display, style="#c0caf5")
    styles = {"command": "bold #7aa2f7", "option": "#7dcfff",
              "placeholder": "italic #e0af68", "text": "#c0caf5"}
    for span in command.spans:
        if 0 <= span.start < span.end <= len(command.display):
            text.stylize(styles[span.kind], span.start + 2, span.end + 2)
    return text


class SearchInput(Input):
    """Input with externally supplied, generation-checked completion hints."""

    BINDINGS = [*Input.BINDINGS,
                Binding("down", "browse", show=False),
                Binding("escape", "browse", show=False)]

    class BrowseRequested(Message):
        pass

    def __init__(self, value: str = "", **kwargs) -> None:
        super().__init__(value=value, placeholder="어떤 명령어가 궁금해요?  예: tar, git, curl",
                         **kwargs)
        self.completion: str | None = None
        self.completion_prefix = ""

    def set_completion(self, prefix: str, completion: str | None) -> None:
        self.completion_prefix = prefix
        self.completion = completion

    def action_cursor_right(self, select: bool = False) -> None:
        if (not select and self.cursor_at_end and self.completion
                and self.value == self.completion_prefix
                and self.completion.startswith(self.value)):
            self.value = self.completion
            self.cursor_position = len(self.value)
            self.completion = None
        else:
            super().action_cursor_right(select)

    def action_browse(self) -> None:
        self.post_message(self.BrowseRequested())


class SourceBadge(Static):
    def __init__(self, label: str, kind: str, **kwargs) -> None:
        super().__init__(Text(label), classes=f"source-badge badge-{kind}", **kwargs)


class SourceBar(Horizontal):
    def compose(self) -> ComposeResult:
        yield Static("tman", id="command-title", markup=False)
        yield SourceBadge("", "en", id="source-language")
        yield SourceBadge("", "platform", id="source-platform")
        yield SourceBadge("man · 로컬", "man", id="source-man")
        yield SourceBadge("", "translated", id="source-translation")
        yield SourceBadge("원문 보기", "original", id="source-original")

    def reset(self, command: str = "tman") -> None:
        self.query_one("#command-title", Static).update(Text(command))
        for badge in self.query(SourceBadge):
            badge.display = False

    def set_page(self, page: TldrPage) -> None:
        self.query_one("#command-title", Static).update(Text(page.name))
        badge = self.query_one("#source-language", SourceBadge)
        badge.set_classes(f"source-badge badge-{page.source.language}")
        badge.update(Text("ko · 한국어 tldr" if page.source.language == "ko" else "en · 영어 tldr"))
        badge.display = True
        platform = self.query_one("#source-platform", SourceBadge)
        platform.update(Text(page.source.platform))
        platform.display = True

    def set_translation(self, successful: int, total: int, original: bool) -> None:
        badge = self.query_one("#source-translation", SourceBadge)
        badge.display = successful > 0
        complete = total > 0 and successful == total
        badge.set_classes(f"source-badge badge-{'translated' if complete else 'partial'}")
        badge.update(Text("한국어로 번역" if complete else f"일부 번역 {successful}/{total}"))
        self.query_one("#source-original", SourceBadge).display = original


class ExampleCard(Vertical, can_focus=True):
    BINDINGS = [Binding("enter", "copy", show=False)]

    class Selected(Message):
        def __init__(self, card: ExampleCard) -> None:
            self.card = card
            super().__init__()

    class CopyRequested(Message):
        def __init__(self, card: ExampleCard) -> None:
            self.card = card
            super().__init__()

    def __init__(self, card_id: str, title: str, command: CommandText, *,
                 recommendation: bool = False, note: str = "") -> None:
        super().__init__(id=dom_id("card", card_id),
                         classes="example-card selectable scroll-anchor" +
                         (" recommendation" if recommendation else ""))
        self.card_id, self.title, self.command = card_id, title, command
        self.note = note
        self.recommendation = recommendation

    def compose(self) -> ComposeResult:
        yield Static(Text(self.title), classes="example-title")
        yield Static(Text(self.note), classes="easy-note")
        yield Static(command_text(self.command), classes="command-code")

    def on_mount(self) -> None:
        self.query_one(".easy-note", Static).display = bool(self.note)

    def set_title(self, title: str) -> None:
        self.query_one(".example-title", Static).update(Text(title))

    def set_note(self, note: str) -> None:
        self.note = note
        widget = self.query_one(".easy-note", Static)
        widget.update(Text(note))
        widget.display = bool(note)

    def on_focus(self) -> None:
        self.post_message(self.Selected(self))

    def on_click(self, event: events.Click) -> None:
        event.stop()
        self.focus()

    def action_copy(self) -> None:
        self.post_message(self.CopyRequested(self))


class CommandChoice(Static, can_focus=True):
    BINDINGS = [Binding("enter", "choose", show=False)]

    class Selected(Message):
        def __init__(self, choice: CommandChoice) -> None:
            self.choice = choice
            super().__init__()

    class Chosen(Message):
        def __init__(self, command: str) -> None:
            self.command = command
            super().__init__()

    def __init__(self, command: str, *, hint: str = "") -> None:
        label = Text(f"  {command}", style="bold #7aa2f7")
        if hint:
            label.append(f"  {hint}", style="#a9b1d6")
        super().__init__(label, id=dom_id("choice", command),
                         classes="command-choice selectable scroll-anchor")
        self.command = command
        self.card_id = f"choice:{command}"

    def on_focus(self) -> None:
        self.post_message(self.Selected(self))

    def on_click(self, event: events.Click) -> None:
        event.stop()
        self.action_choose()

    def action_choose(self) -> None:
        self.post_message(self.Chosen(self.command))


@dataclass(frozen=True)
class ScrollAnchor:
    widget_id: str
    offset: int


class AnchoredScroll(VerticalScroll):
    def capture_anchor(self) -> ScrollAnchor | None:
        viewport = self.scrollable_content_region
        for widget in self.query(".scroll-anchor"):
            if widget.id and widget.region.overlaps(viewport):
                return ScrollAnchor(widget.id, widget.region.y - viewport.y)
        return None

    def restore_anchor(self, anchor: ScrollAnchor | None) -> None:
        if anchor is None:
            return
        for widget in self.query(".scroll-anchor"):
            if widget.id == anchor.widget_id:
                self.scroll_to(y=self.scroll_y + widget.region.y -
                               self.scrollable_content_region.y - anchor.offset,
                               animate=False, force=True)
                break


class ManBlockView(Static):
    def __init__(self, block: ManBlock) -> None:
        self.block = block
        self.boundary_label = ""
        self._display_text = block.source
        super().__init__(id=dom_id("man", block.id),
                         classes=f"man-block man-{block.kind} scroll-anchor")
        self.set_text(block.source)

    def set_text(self, value: str) -> None:
        self._display_text = value
        block = self.block
        value = block.display_label if block.kind == "heading" and block.display_label else value
        indented = "\n".join(block.indent + line for line in value.split("\n"))
        style = {"heading": "bold #bb9af7", "option": "#7dcfff",
                 "synopsis": "#7dcfff", "code": "#9ece6a",
                 "see_also": "#7aa2f7"}.get(block.kind, "#c0caf5")
        text = Text()
        if self.boundary_label:
            text.append(self.boundary_label + "\n", style="bold #e0af68")
        text.append(indented, style=style)
        self.update(text)

    def set_boundary(self, label: str) -> None:
        if label != self.boundary_label:
            self.boundary_label = label
            self.set_text(self._display_text)


class ManViewport(AnchoredScroll):
    class VisibleTarget(Message):
        def __init__(self, document_id: str, ordinal: int) -> None:
            self.document_id, self.ordinal = document_id, ordinal
            super().__init__()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.document_id: str | None = None
        self._last_report: tuple[str, int] | None = None

    def watch_scroll_y(self, old_value: float, new_value: float) -> None:
        super().watch_scroll_y(old_value, new_value)
        if self.is_mounted:
            self.call_after_refresh(self.report_visible)

    def on_resize(self) -> None:
        self.call_after_refresh(self.report_visible)

    def report_visible(self) -> None:
        if not self.document_id or not self.display or not self.is_on_screen:
            return
        viewport = self.scrollable_content_region
        if viewport.height <= 0:
            return
        last = -1
        # Regions use rendered terminal geometry, not an assumed row/paragraph ratio.
        # Include a preceding target when the visible area contains only headings/code.
        for widget in self.query(ManBlockView):
            if widget.region.y >= viewport.bottom:
                break
            if widget.block.target_ordinal is not None:
                last = widget.block.target_ordinal
        report = (self.document_id, last)
        if report != self._last_report:
            self._last_report = report
            self.post_message(self.VisibleTarget(*report))


class ActivityBar(Vertical):
    def compose(self) -> ComposeResult:
        yield Static("명령어를 검색해 보세요.", id="activity-message", markup=False)
        yield ProgressBar(total=1, show_eta=False, show_percentage=False,
                          id="translation-progress")
        yield Static("", id="progress-summary", markup=False)

    def on_mount(self) -> None:
        self.clear_progress()

    def set_status(self, message: str, *, kind: str = "info") -> None:
        widget = self.query_one("#activity-message", Static)
        widget.update(Text(message))
        widget.set_classes(f"status-{kind}")

    def clear_progress(self) -> None:
        self.query_one(ProgressBar).display = False
        self.query_one("#progress-summary", Static).display = False

    def set_progress(self, progress: TranslationProgress) -> None:
        bar = self.query_one(ProgressBar)
        bar.display = True
        bar.update(total=max(1, progress.total), progress=progress.successful)
        summary = self.query_one("#progress-summary", Static)
        summary.display = True
        if progress.total == 0:
            text = "번역할 문단 없음"
        elif progress.successful == progress.total:
            text = f"man 번역 완료 · {progress.successful}/{progress.total}문단"
        else:
            text = (f"man 번역 {progress.successful}/{progress.total}문단 · "
                    f"예약 {progress.reserved} · 처리 중 {progress.in_flight} · "
                    f"실패 {progress.failed} · 미예약 {progress.total - progress.reserved}")
        if progress.failed:
            text += " · r 실패 재시도"
        summary.update(Text(text))


class ShortcutBar(Static):
    def __init__(self) -> None:
        text = Text()
        for key, label in [("/", "검색"), ("1/2", "사용 예/man"), ("↑↓", "선택"),
                           ("c/Enter", "복사"), ("o", "원문"), ("g", "목표"),
                           ("q", "종료")]:
            text.append(f" {key} ", style="bold #7dcfff")
            text.append(f"{label}  ", style="#a9b1d6")
        super().__init__(text, id="shortcut-bar")


class GoalScreen(ModalScreen[str | None]):
    BINDINGS = [Binding("escape", "cancel", "취소", priority=True)]

    def __init__(self, goal: str) -> None:
        super().__init__()
        self.goal = goal

    def compose(self) -> ComposeResult:
        with Vertical(id="goal-dialog"):
            yield Label("지금 무엇을 하려고 하나요?", classes="dialog-title")
            yield Input(value=self.goal, placeholder="목표를 한 줄로 입력하세요.", id="goal-input")
            with Horizontal(classes="dialog-buttons"):
                yield Button("취소", id="goal-cancel")
                yield Button("적용", id="goal-apply", variant="primary")

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.dismiss(event.value.strip())

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.dismiss(self.query_one(Input).value.strip() if event.button.id == "goal-apply" else None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class DocumentTabs(Vertical):
    """Reusable usage-example and local-man tab layout."""

    def compose(self) -> ComposeResult:
        with TabbedContent(initial="tab-tldr", id="document-tabs"):
            with TabPane("사용 예 0", id="tab-tldr"):
                with AnchoredScroll(id="tldr-container"):
                    yield Static("어떤 명령어가 궁금해요?", id="page-status", markup=False)
                    yield Static("", id="page-description", classes="scroll-anchor", markup=False)
                    yield Static("", id="more-info", classes="scroll-anchor", markup=False)
                    yield Static("", id="easy-introduction", classes="scroll-anchor", markup=False)
                    yield Static("★ 지금 상황 추천", id="recommendation-heading", markup=False)
                    yield Vertical(id="recommendations")
                    yield Vertical(id="example-cards")
                    yield Vertical(id="suggestion-list")
            with TabPane("man", id="tab-man"):
                with ManViewport(id="man-scroll"):
                    yield Static("명령어를 검색하면 로컬 man을 함께 보여 드려요.",
                                 id="man-status", markup=False)
                    yield Vertical(id="man-blocks")
                    yield Static("", id="man-boundary", markup=False)
