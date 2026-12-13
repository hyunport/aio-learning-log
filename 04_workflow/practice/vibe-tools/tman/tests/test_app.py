import asyncio
from pathlib import Path

import pytest
from textual.widgets import Input, Static, TabbedContent

from tman.app import TmanApp
from tman.contracts import (
    Completion, CompletionReply, ExampleNote, ExplanationsReady, ExplanationSet, Failure,
    InitialWorkFinished, ManLoaded, Notice, Recommendation, RecommendationsReady, Result,
    SourcesFinished, Suggestion, SuggestionsReady, TldrLoaded, TranslationProgress,
    TranslationUpdate, TranslationUpdated, UnitPatch,
)
from tman.widgets import CommandChoice, ExampleCard, GoalScreen, ManBlockView, ManViewport, SearchInput
from ui_fakes import FakeClipboard, FakeController, make_man, make_page, ready


def contents(app, selector):
    value = app.query_one(selector, Static).content
    return value.plain if hasattr(value, "plain") else str(value)


def patch_event(token, document, *patches, progress=None):
    return TranslationUpdated(token, TranslationUpdate(document.document_id, patches, progress))


async def open_page(app, controller, pilot, page=None):
    token = await ready(app, controller)
    await app.apply_event(TldrLoaded(token, Result.success(page or make_page())))
    await pilot.pause()
    return token


@pytest.mark.asyncio
async def test_initial_choices_input_focus_and_enter_navigation():
    controller = FakeController()
    app = TmanApp(controller=controller, clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        await pilot.pause()
        assert app.theme == "tokyo-night"
        assert isinstance(app.focused, SearchInput)
        assert [item.command for item in app.query(CommandChoice)] == ["tar", "ls", "git", "curl"]
        await pilot.press("down", "enter")
        await pilot.pause()
        assert app.active_token.command == "tar"
        assert len(controller.queries) == 1
    assert controller.closed


@pytest.mark.asyncio
async def test_real_event_stream_renders_raw_page_without_waiting_for_man():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        token = await ready(app, controller)
        await controller.queues[token].put(TldrLoaded(token, Result.success(make_page())))
        await pilot.pause()
        assert len(app.query(ExampleCard)) == 4
        assert app.source_loading["man"]
        assert "[bold]literal[/bold]" in contents(app, "#page-description")
        assert contents(app, "#source-language") == "en · 영어 tldr"
        assert str(app.query_one(TabbedContent).get_tab("tab-tldr").label) == "사용 예 4"


@pytest.mark.asyncio
async def test_arrow_selection_and_exact_copy_with_enter_and_c():
    controller, clipboard = FakeController(), FakeClipboard()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=clipboard)
    async with app.run_test(size=(100, 34)) as pilot:
        await open_page(app, controller, pilot)
        await pilot.press("down", "enter", "c")
        await pilot.pause()
        assert clipboard.copied == ["tar -cvf archive1.tar path/to/directory"] * 2
        assert contents(app, "#activity-message") == "복사했어요."
        assert len(controller.queries) == 1


@pytest.mark.asyncio
async def test_printable_shortcuts_stay_in_search_and_ctrl_c_exits():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        await open_page(app, controller, pilot)
        await pilot.press("/")
        search = app.query_one(SearchInput)
        search.value = ""
        await pilot.press("q", "c", "o", "g", "1", "2", "/")
        assert search.value == "qcog12/"
        assert not app.show_original
        assert app.query_one(TabbedContent).active == "tab-tldr"
        await pilot.press("ctrl+c")
    assert controller.closed


@pytest.mark.asyncio
async def test_autocomplete_accepts_right_arrow_at_end_only():
    app = TmanApp(controller=FakeController(), clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        search = app.query_one(SearchInput)
        search.value = "doc"
        search.cursor_position = 3
        await pilot.pause()
        assert search.completion == "docker"
        assert "→ docker" in contents(app, "#completion-hint")
        search.cursor_position = 0
        await pilot.press("right")
        assert search.value == "doc"
        search.cursor_position = 3
        await pilot.press("right")
        assert search.value == "docker"


@pytest.mark.asyncio
async def test_late_autocomplete_does_not_override_new_prefix():
    controller = FakeController()
    started, release = asyncio.Event(), asyncio.Event()

    async def complete(prefix, request_id):
        if prefix == "d":
            started.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return CompletionReply(request_id, prefix, Result.success((Completion("docker"),)))
        return CompletionReply(request_id, prefix, Result.success((Completion("git"),)))

    controller.completion_handler = complete
    app = TmanApp(controller=controller, clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        search = app.query_one(SearchInput)
        search.value = "d"
        await asyncio.wait_for(started.wait(), 2)
        search.value = "g"
        await pilot.pause()
        release.set()
        await pilot.pause()
        assert search.completion == "git"
        assert contents(app, "#completion-hint").startswith("→ git")


@pytest.mark.asyncio
async def test_stale_token_and_wrong_document_are_discarded():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        old = await open_page(app, controller, pilot)
        app.load_command("git")
        current = await ready(app, controller)
        page = make_page("git")
        await app.apply_event(TldrLoaded(current, Result.success(page)))
        await app.apply_event(TldrLoaded(old, Result.success(make_page("tar"))))
        await app.apply_event(Notice(old, Failure("INTERNAL", "stale notice")))
        await app.apply_event(patch_event(current, make_page("tar"),
            UnitPatch(page.descriptions[0].id, "translated", "WRONG", None)))
        assert app.page.name == "git"
        assert "WRONG" not in contents(app, "#page-description")
        assert "stale notice" not in contents(app, "#activity-message")
        assert old in controller.closed_queries


@pytest.mark.asyncio
async def test_original_overlay_keeps_card_objects_selection_and_partial_badges():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        page = make_page()
        token = await open_page(app, controller, pilot, page)
        await pilot.press("down", "o")
        selected = app.selected_card_id
        card = app._cards[page.examples[1].id]
        await app.apply_event(patch_event(token, page,
            UnitPatch(page.descriptions[0].id, "translated", "압축 파일 관리 도구.", None),
            UnitPatch(page.examples[1].description.id, "translated", "압축 파일 생성", None)))
        assert contents(app, "#page-description").startswith("An archiving")
        assert contents(app, "#source-language") == "en · 영어 tldr"
        assert contents(app, "#source-translation") == "일부 번역 2/5"
        await pilot.press("o")
        assert contents(app, "#page-description") == "압축 파일 관리 도구."
        assert app._cards[page.examples[1].id] is card
        assert app.selected_card_id == selected
        assert card.query_one(".example-title", Static).content.plain == "압축 파일 생성"


@pytest.mark.asyncio
async def test_copy_failure_does_not_change_selection_or_report_success():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard(fail=True))
    async with app.run_test(size=(100, 34)) as pilot:
        await open_page(app, controller, pilot)
        selected = app.selected_card_id
        await pilot.press("c")
        assert app.selected_card_id == selected
        assert contents(app, "#activity-message") == "복사에 실패했어요."


@pytest.mark.asyncio
async def test_invalid_search_preserves_document_and_token():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        token = await open_page(app, controller, pilot)
        card = next(iter(app._cards.values()))
        app.load_command("tar; whoami")
        await pilot.pause()
        assert app.active_token == token
        assert card.is_mounted
        assert app.page.name == "tar"


@pytest.mark.asyncio
async def test_explanations_recommendations_limit_and_literal_text():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        page = make_page()
        token = await open_page(app, controller, pilot, page)
        await app.apply_event(ExplanationsReady(token, Result.success(ExplanationSet(
            page.document_id, "파일을 한데 모아요.", (ExampleNote(page.examples[0].id, "쉽게 설명"),)))))
        recommendations = tuple(Recommendation(str(i), f"추천 {i}", "목표에 맞는 예", page.examples[0].command)
                                for i in range(5))
        await app.apply_event(RecommendationsReady(token, Result.success(recommendations)))
        assert len(app.query(".recommendation")) == 3
        assert contents(app, "#easy-introduction") == "파일을 한데 모아요."
        assert app._cards[page.examples[0].id].note == "쉽게 설명"
        assert app.page.raw_markdown == "# raw source"


@pytest.mark.asyncio
async def test_man_activation_and_real_visible_ordinal_scroll():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(75, 30)) as pilot:
        token = await open_page(app, controller, pilot)
        document = make_man(count=40, long=True)
        await app.apply_event(ManLoaded(token, Result.success(document)))
        await pilot.press("2")
        await pilot.pause()
        assert controller.activated == [token]
        viewport = app.query_one(ManViewport)
        target = app._man_blocks[document.translation_units[12].id]
        viewport.scroll_to_widget(target, animate=False, top=True)
        await pilot.pause()
        viewport.report_visible()
        await pilot.pause()
        visible = [view.block.target_ordinal for view in app.query(ManBlockView)
                   if view.block.target_ordinal is not None
                   and view.region.overlaps(viewport.scrollable_content_region)]
        assert visible and controller.advanced[-1] == (token, max(visible))
        assert viewport.scroll_y > max(visible)  # Wrapping makes row != ordinal.
        old = viewport.scroll_y
        await pilot.press("down")
        await pilot.pause()
        assert viewport.scroll_y > old
        await pilot.press("1", "2")
        assert controller.activated == [token]


@pytest.mark.asyncio
async def test_man_overlay_scroll_anchor_progress_and_retry():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(85, 32)) as pilot:
        token = await open_page(app, controller, pilot)
        document = make_man(count=450, long=True)
        await app.apply_event(ManLoaded(token, Result.success(document)))
        await pilot.press("2")
        viewport = app.query_one(ManViewport)
        anchor_widget = app._man_blocks[document.translation_units[265].id]
        viewport.scroll_to_widget(anchor_widget, animate=False, top=True)
        await pilot.pause()
        anchor = viewport.capture_anchor()
        progress = TranslationProgress(450, 300, 20, 270, 1)
        failed = document.translation_units[268].id
        await app.apply_event(patch_event(token, document,
            UnitPatch(document.translation_units[10].id, "translated", "짧아진 번역", None),
            UnitPatch(failed, "failed", None, Failure("TIMEOUT", "번역 시간 초과", True)),
            progress=progress))
        await pilot.pause()
        assert viewport.capture_anchor() == anchor
        assert "실패 1" in contents(app, "#progress-summary")
        assert "미예약 150" in contents(app, "#progress-summary")
        assert app._man_blocks[document.translation_units[300].id].boundary_label
        assert "완료" not in contents(app, "#progress-summary")
        await pilot.press("r")
        assert controller.retried == [(token, (failed,))]
        assert any(ordinal >= 260 for _, ordinal in controller.advanced)
        block = app._man_blocks[document.translation_units[10].id]
        assert block.content.plain == "  짧아진 번역"
        Path("/private/tmp/tman-w2/artifacts/man-progress.svg").write_text(app.export_screenshot(), encoding="utf-8")
        await pilot.press("o")
        assert block.content.plain.startswith("  Paragraph 10:")
        original_anchor = viewport.capture_anchor()
        await app.apply_event(patch_event(token, document,
            UnitPatch(document.translation_units[265].id, "translated", "저장된 번역", None),
            progress=TranslationProgress(450, 450, 20, 400, 1)))
        await pilot.pause()
        assert viewport.capture_anchor() == original_anchor
        assert app._man_blocks[document.translation_units[265].id].content.plain.startswith("  Paragraph 265:")
        await pilot.press("o")
        assert app._man_blocks[document.translation_units[265].id].content.plain == "  저장된 번역"


@pytest.mark.asyncio
async def test_goal_modal_preserves_typing_and_starts_new_generation():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", initial_goal="old", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        old = await open_page(app, controller, pilot)
        await pilot.press("g")
        assert isinstance(app.screen, GoalScreen)
        Path("/private/tmp/tman-w2/artifacts/goal-dialog.svg").write_text(app.export_screenshot(), encoding="utf-8")
        goal = app.screen.query_one(Input)
        goal.value = ""
        await pilot.press("q", "g", "1", "2", "enter")
        await pilot.pause()
        assert app.active_token.generation > old.generation
        assert controller.queries[-1][1] == "qg12"


@pytest.mark.asyncio
async def test_not_found_suggestions_and_independent_man():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="gti", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        token = await ready(app, controller)
        await app.apply_event(TldrLoaded(token, Result.failure(Failure("NOT_FOUND", "tldr에 'gti' 페이지가 없어요."))))
        await app.apply_event(SuggestionsReady(token, Result.success((Suggestion("git", 1),))))
        await app.apply_event(ManLoaded(token, Result.success(make_man("gti", count=2))))
        assert "gti" in contents(app, "#page-status")
        assert app.man_document.command == "gti"
        await pilot.press("enter")
        await pilot.pause()
        assert app.active_token.command == "git"


@pytest.mark.asyncio
async def test_finished_events_do_not_close_stream_and_export_theme():
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        page = make_page(language="ko")
        token = await open_page(app, controller, pilot, page)
        await app.apply_event(SourcesFinished(token))
        await app.apply_event(InitialWorkFinished(token))
        await app.apply_event(ManLoaded(token, Result.success(make_man(count=2))))
        assert app._event_worker.is_running
        assert contents(app, "#source-language") == "ko · 한국어 tldr"
        screenshot = app.export_screenshot()
        assert "#7aa2f7" in screenshot
        assert "#9ece6a" in screenshot
        Path("/private/tmp/tman-w2/artifacts/tokyo-night.svg").write_text(screenshot, encoding="utf-8")


@pytest.mark.parametrize("size", [(40, 18), (80, 24)])
@pytest.mark.asyncio
async def test_narrow_terminal_layout_stays_usable(size):
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=size) as pilot:
        await open_page(app, controller, pilot)
        assert app.query_one(SearchInput).region.width > 0
        assert app.query_one("#tldr-container").region.height > 0
        await pilot.press("down", "c")
        assert app.clipboard_adapter.copied


@pytest.mark.asyncio
async def test_duplicate_man_activation_does_not_cancel_in_flight_request():
    controller = FakeController()
    started, release = asyncio.Event(), asyncio.Event()

    async def activate(token):
        started.set()
        await release.wait()
        controller.activated.append(token)

    controller.activate_man = activate
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        token = await open_page(app, controller, pilot)
        await pilot.press("2")
        await asyncio.wait_for(started.wait(), 2)
        app._activate_man(token)
        release.set()
        await pilot.pause()
        assert controller.activated == [token]


@pytest.mark.parametrize("progress,expected", [
    (TranslationProgress(0, 0, 0, 0, 0), "번역할 문단 없음"),
    (TranslationProgress(2, 2, 0, 2, 0), "man 번역 완료 · 2/2문단"),
    (TranslationProgress(2, 2, 0, 1, 1), "실패 1"),
])
@pytest.mark.asyncio
async def test_progress_empty_complete_and_failed_states(progress, expected):
    controller = FakeController()
    app = TmanApp(controller=controller, initial_command="tar", clipboard=FakeClipboard())
    async with app.run_test(size=(100, 34)) as pilot:
        token = await ready(app, controller)
        document = make_man(count=progress.total)
        await app.apply_event(ManLoaded(token, Result.success(document)))
        await app.apply_event(patch_event(token, document, progress=progress))
        assert expected in contents(app, "#progress-summary")
        if progress.failed:
            assert "완료" not in contents(app, "#progress-summary")
