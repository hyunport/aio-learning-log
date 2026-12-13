"""Textual TUI. 파이프라인의 단계가 끝날 때마다 탭이 하나씩 늘어난다.

탭은 crew.yaml이 정한 역할을 실행한 결과 그대로 만들어지므로, 이 파일에는 특정 역할 이름이 없다.
"""

from __future__ import annotations

from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.content import Content
from textual.widgets import Footer, Header, Input, Static, TabbedContent, TabPane, Tabs
from textual.worker import get_current_worker

from .display import format_step_title
from .llm import LLMProvider
from .models import CrewConfig, CrewRunResult, StepResult
from .pipeline import CrewPipeline
from .redact import redact

INTRO = "아래 입력창에 질문을 쓰고 Enter를 누르면 역할들이 차례로 일합니다.\n역할마다 탭이 생기고, 탭 제목에 결과(✔/✘)와 걸린 시간이 표시됩니다."


class CrewApp(App[None]):
    """crew.yaml의 역할들을 순서대로 실행하고 결과를 단계별 탭으로 보여 준다."""

    TITLE = "tcrew"
    CSS = """
    #tabs { height: 1fr; }
    #question { margin: 0 1; }
    #status { height: 1; padding: 0 1; color: $text-muted; }
    """
    BINDINGS = [
        Binding("q", "quit", "종료"),
        Binding("ctrl+c", "quit", "종료", priority=True, show=False),
        Binding("escape", "focus_tabs", "탭 이동"),
    ]

    def __init__(
        self,
        config: CrewConfig,
        provider: LLMProvider,
        question: str | None = None,
        runs_dir: str | Path | None = "runs",
    ) -> None:
        super().__init__()
        self.config = config
        self.provider = provider
        self.initial_question = question
        self.runs_dir = runs_dir
        self.steps: list[StepResult] = []  # 이번 실행에서 끝난 단계들
        self.last_result: CrewRunResult | None = None
        self.log_paths: list[str] = []  # 이 세션에서 저장된 기록 파일들
        self.running = False
        self.status_text = ""
        self.sub_title = f"역할 {len(config.roles)}개: " + " → ".join(r.name for r in config.roles)

    # ---- 화면 -------------------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(id="tabs"):
            with TabPane("안내", id="intro"):
                yield Static(INTRO, markup=False)
        yield Input(placeholder="역할들에게 맡길 질문을 입력하세요...", id="question")
        yield Static("", id="status", markup=False)
        yield Footer()

    async def on_mount(self) -> None:
        self._set_status("준비 — 질문을 입력하고 Enter")
        question_input = self.query_one("#question", Input)
        question_input.focus()
        if self.initial_question:
            question_input.value = self.initial_question
            await self.start_run(self.initial_question)

    def _set_status(self, text: str) -> None:
        self.status_text = text
        self.query_one("#status", Static).update(Content(text))  # Content는 [ ] 를 마크업으로 읽지 않는다

    def action_focus_tabs(self) -> None:
        """입력창에서 빠져나와 탭을 화살표로 고르거나 q로 종료할 수 있게 한다."""
        self.query_one(Tabs).focus()

    # ---- 실행 -------------------------------------------------------------------

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        question = event.value.strip()
        if not question:
            self._set_status("질문이 비어 있습니다. 질문을 입력하세요.")
            return
        await self.start_run(question)

    async def start_run(self, question: str) -> None:
        if self.running:
            return
        self.running = True
        self.steps.clear()
        self.last_result = None
        question_input = self.query_one("#question", Input)
        question_input.disabled = True
        await self.query_one("#tabs", TabbedContent).clear_panes()
        self._set_status("실행 중… 첫 역할을 기다리는 중")
        self._run_crew(question)

    @work(thread=True, exclusive=True, exit_on_error=False)
    def _run_crew(self, question: str) -> None:
        """작업 스레드: 화면은 건드리지 않고 call_from_thread로만 UI 스레드에 넘긴다."""
        worker = get_current_worker()

        def on_step(step: StepResult) -> None:
            if not worker.is_cancelled:
                self._post(self._on_step, step)

        try:
            result = CrewPipeline(self.config, self.provider, on_step_complete=on_step, runs_dir=self.runs_dir).run(question)
        except Exception as e:  # 파이프라인 밖의 예기치 못한 오류도 화면에 알린다 (키는 가린다)
            self._post(self._on_crash, redact(f"{type(e).__name__}: {e}"))
            return
        if not worker.is_cancelled:
            self._post(self._on_done, result)

    def _post(self, callback, *args) -> None:
        try:
            self.call_from_thread(callback, *args)
        except Exception:  # 앱이 이미 닫혔으면 보낼 곳이 없다
            pass

    # ---- UI 스레드에서 불리는 갱신 -------------------------------------------------

    async def _on_step(self, step: StepResult) -> None:
        self.steps.append(step)
        index = len(self.steps)
        body = Static(step.output or "(출력 없음)", markup=False)
        pane = TabPane(Content(format_step_title(step)), VerticalScroll(body), id=f"step-{index}")
        tabs = self.query_one("#tabs", TabbedContent)
        await tabs.add_pane(pane)
        tabs.active = pane.id or ""
        self._set_status(f"실행 중… {index}단계 완료 ({step.role})")

    def _finish_run(self) -> None:
        self.running = False
        question_input = self.query_one("#question", Input)
        question_input.disabled = False
        question_input.value = ""
        question_input.focus()

    def _on_done(self, result: CrewRunResult) -> None:
        self.last_result = result
        if result.log_path:
            self.log_paths.append(result.log_path)
        total = sum(s.elapsed_sec for s in result.steps)
        log = f" · 기록: {result.log_path}" if result.log_path else ""
        if result.halted:
            text = f"멈춤 — 검토를 통과하지 못해 이후 역할을 실행하지 않았습니다 (사람이 확인하세요) · {total:.1f}s{log}"
        elif not result.ok:
            last = result.steps[-1] if result.steps else None
            detail = f" ({last.role}: {last.output.splitlines()[0]})" if last and last.output else ""
            text = f"오류 — 실행이 중단되었습니다{detail}{log}"
        else:
            text = f"완료 — {len(result.steps)}단계, 총 {total:.1f}s{log}"
        if result.log_error:
            text += f" · 경고: 기록 저장 실패 ({result.log_error})"
        self._set_status(text)
        self._finish_run()

    def _on_crash(self, message: str) -> None:
        self._set_status(f"오류 — {message}")
        self._finish_run()
