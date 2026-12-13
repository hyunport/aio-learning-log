import asyncio
import threading
from types import SimpleNamespace

from textual.widgets import Input, ListView

from tdoc.schema import Hit, QAResult
from tdoc.tui import TDocApp

LONG_TEXT = "## 긴 섹션\n\n" + "\n".join(f"{i}번째 줄 [bold]마크업아님[/bold]" for i in range(200)) + "\n```\ncode\n```\n끝줄"


def make_hits():
    return [
        Hit(1, "a#1", "a.md", "비밀번호", 0.9, "비밀번호는 12자 이상"),
        Hit(2, "b#1", "sub/b.md", "긴 섹션", 0.7, LONG_TEXT),
        Hit(3, "c#1", "c.md", "(본문)", 0.5, "세 번째"),
    ]


def fake_index(root, *, chunking, embedding, db_dir):
    return SimpleNamespace(indexed_files=8, indexed_chunks=42)


def make_answer(calls=None, gate=None, fail=None):
    def answer(question, *, root, chunking, top_k, min_score, embedding, llm, db_dir):
        if calls is not None:
            calls.append((question, top_k))
        if gate is not None and question in gate:
            gate[question].wait(5)
        if fail and question == fail:
            raise RuntimeError("provider down")
        hits = make_hits()[:top_k]
        return QAResult(question, f"답: {question} [1]", hits[0].score, hits, ["a.md"])

    return answer


def make_app(**kw):
    kw.setdefault("index_fn", fake_index)
    kw.setdefault("answer_fn", make_answer())
    return TDocApp("/docs", chunking="section", top_k=3, provider="fake", **kw)


async def wait_until(pilot, cond, timeout=5.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not cond():
        assert loop.time() < end, "timeout"
        await pilot.pause(0.02)


async def ask(app, pilot, text):
    q = app.query_one("#question", Input)
    q.focus()
    q.value = text
    await pilot.press("enter")


def run(coro):
    asyncio.run(coro)


def test_header_shows_counts_and_settings():
    async def main():
        app = make_app()
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            header = str(app.query_one("#header").render())
            for s in ("문서 8", "청크 42", "chunking=section", "provider=fake", "top_k=3"):
                assert s in header

    run(main())


def test_submit_shows_answer_and_evidence_rows():
    async def main():
        app = make_app()
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            await ask(app, pilot, "비밀번호 길이")
            await wait_until(pilot, lambda: app.result is not None)
            assert "답: 비밀번호 길이 [1]" in str(app.query_one("#answer").render())
            lv = app.query_one("#hits", ListView)
            assert len(lv.children) == 3
            assert "[2] 0.7000  sub/b.md  § 긴 섹션" in str(lv.children[1].query_one("Label").render())
            assert app.source_text == "비밀번호는 12자 이상"

    run(main())


def test_evidence_selection_shows_full_source_same_number():
    async def main():
        app = make_app()
        async with app.run_test(size=(100, 30)) as pilot:
            await wait_until(pilot, lambda: app.ready)
            await ask(app, pilot, "q")
            await wait_until(pilot, lambda: app.result is not None)
            lv = app.query_one("#hits", ListView)
            lv.focus()
            await pilot.press("down", "enter")
            await pilot.pause()
            assert lv.index == 1 and app.hits[1].rank == 2
            assert app.source_text == LONG_TEXT  # 잘리지 않음
            scroll = app.query_one("#source_scroll")
            assert scroll.max_scroll_y > 0
            scroll.scroll_end(animate=False)
            await pilot.pause()
            assert scroll.scroll_y == scroll.max_scroll_y
            assert "끝줄" in str(app.query_one("#source").render())
            assert "[bold]마크업아님[/bold]" in str(app.query_one("#source").render())

    run(main())


def test_top_k_change_is_used_for_next_question():
    async def main():
        calls = []
        app = make_app(answer_fn=make_answer(calls))
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            app.query_one("#top_k", Input).value = "2"
            await pilot.pause()
            await ask(app, pilot, "q")
            await wait_until(pilot, lambda: app.result is not None)
            assert calls == [("q", 2)]
            assert len(app.query_one("#hits", ListView).children) == 2
            assert "top_k=2" in str(app.query_one("#header").render())

    run(main())


def test_slow_worker_keeps_ui_responsive_and_stale_result_ignored():
    async def main():
        gate = {"old": threading.Event()}
        app = make_app(answer_fn=make_answer(gate=gate))
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            await ask(app, pilot, "old")
            await pilot.pause()
            assert app.query_one("#loading").has_class("busy")
            # 워커가 막혀 있어도 입력 이벤트 처리
            q = app.query_one("#question", Input)
            q.value = ""
            await pilot.press("n", "e", "w")
            assert q.value == "new"
            await pilot.press("enter")
            await wait_until(pilot, lambda: app.result is not None)
            assert app.result.question == "new"
            gate["old"].set()
            await pilot.pause(0.2)
            assert app.result.question == "new"
            assert not app.query_one("#loading").has_class("busy")

    run(main())


def test_error_then_reinput():
    async def main():
        app = make_app(answer_fn=make_answer(fail="bad"))
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            await ask(app, pilot, "bad")
            await wait_until(pilot, lambda: app.status_text.startswith("오류"))
            assert "provider down" in app.status_text
            await ask(app, pilot, "good")
            await wait_until(pilot, lambda: app.result is not None)
            assert app.result.question == "good"

    run(main())


def test_index_failure_retry():
    attempts = []

    def flaky(root, **kw):
        attempts.append(1)
        if len(attempts) == 1:
            raise OSError("disk")
        return fake_index(root, **kw)

    async def main():
        app = make_app(index_fn=flaky)
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.status_text.startswith("색인 실패"))
            await ask(app, pilot, "x")
            await wait_until(pilot, lambda: app.ready)
            assert len(attempts) == 2

    run(main())


def test_quit_while_worker_running():
    async def main():
        gate = {"slow": threading.Event()}
        app = make_app(answer_fn=make_answer(gate=gate))
        async with app.run_test() as pilot:
            await wait_until(pilot, lambda: app.ready)
            await ask(app, pilot, "slow")
            await pilot.pause()
            await pilot.press("ctrl+q")
            await pilot.pause()
            gate["slow"].set()
        assert app.result is None  # 종료 후 위젯 갱신 없음, 예외 없음

    run(main())
