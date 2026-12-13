"""R4 Textual TUI: 질문 입력, 답변, 근거 목록, 선택 청크 원문 뷰어."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List, Optional

from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Input, Label, ListItem, ListView, LoadingIndicator, Static

from .schema import Hit, QAResult

IndexFn = Callable[..., Any]
AnswerFn = Callable[..., QAResult]


def _default_index(root, *, chunking, embedding, db_dir):
    from .indexer import index_folder

    return index_folder(root, chunking=chunking, embedding=embedding, db_dir=db_dir)


def _default_answer(question, *, root, chunking, top_k, min_score, embedding, llm, db_dir):
    from .qa import answer_question

    return answer_question(
        question,
        root=root,
        chunking=chunking,
        top_k=top_k,
        min_score=min_score,
        embedding=embedding,
        llm=llm,
        db_dir=db_dir,
    )


def hit_label(hit: Hit) -> str:
    return f"[{hit.rank}] {hit.score:.4f}  {hit.source}  § {hit.section}"


class TDocApp(App):
    CSS = """
    #header { height: auto; padding: 0 1; background: $boost; }
    #controls { height: auto; }
    #question { width: 1fr; }
    #top_k { width: 12; }
    #status { height: 1; padding: 0 1; }
    #loading { height: 1; display: none; }
    #loading.busy { display: block; }
    #answer { height: auto; max-height: 8; padding: 0 1; border: round $primary; }
    #body { height: 1fr; }
    #hits { width: 2fr; border: round $secondary; }
    #source_scroll { width: 3fr; border: round $accent; }
    """

    BINDINGS = [("ctrl+q", "quit", "종료"), ("escape", "focus_question", "질문")]

    def __init__(
        self,
        root: str | Path,
        *,
        chunking: str = "section",
        top_k: int = 3,
        min_score: float = 0.33,
        embedding: Any = None,
        llm: Any = None,
        db_dir: Optional[str | Path] = None,
        provider: str = "",
        index_fn: Optional[IndexFn] = None,
        answer_fn: Optional[AnswerFn] = None,
    ) -> None:
        super().__init__()
        self.root = root
        self.chunking = chunking
        self.top_k = top_k
        self.min_score = min_score
        self.embedding = embedding
        self.llm = llm
        self.db_dir = db_dir
        self.provider = provider or type(embedding).__name__
        self._index_fn = index_fn or _default_index
        self._answer_fn = answer_fn or _default_answer
        self.doc_count: Optional[int] = None
        self.chunk_count: Optional[int] = None
        self.ready = False
        self.request_id = 0
        self.hits: List[Hit] = []
        self.result: Optional[QAResult] = None
        self.source_text = ""
        self.status_text = ""

    # ---- 화면 ----
    def compose(self) -> ComposeResult:
        yield Static(self._header_text(), id="header")
        with Horizontal(id="controls"):
            yield Input(placeholder="질문을 입력하고 Enter", id="question")
            yield Input(str(self.top_k), placeholder="top_k", id="top_k", type="integer")
        yield Label("", id="status")
        yield LoadingIndicator(id="loading")
        yield Static("", id="answer")
        with Horizontal(id="body"):
            yield ListView(id="hits")
            with VerticalScroll(id="source_scroll"):
                yield Static("", id="source", markup=False)
        yield Footer()

    def _header_text(self) -> str:
        docs = "?" if self.doc_count is None else self.doc_count
        chunks = "?" if self.chunk_count is None else self.chunk_count
        return (
            f"tdoc  문서 {docs} · 청크 {chunks} · chunking={self.chunking} · "
            f"provider={self.provider} · top_k={self.top_k} · min_score={self.min_score}"
        )

    def _refresh_header(self) -> None:
        self.query_one("#header", Static).update(self._header_text())

    def _set_status(self, text: str, busy: bool) -> None:
        self.status_text = text
        self.query_one("#status", Label).update(text)
        self.query_one("#loading").set_class(busy, "busy")

    def on_mount(self) -> None:
        self.query_one("#question", Input).focus()
        self._set_status("색인 중…", True)
        self.run_index()

    # ---- 색인 워커 ----
    @work(thread=True, exclusive=True, group="index")
    def run_index(self) -> None:
        try:
            stats = self._index_fn(
                self.root, chunking=self.chunking, embedding=self.embedding, db_dir=self.db_dir
            )
        except Exception as exc:  # noqa: BLE001 - 화면에 표시하고 재시도 가능
            self._post(self._index_failed, exc)
            return
        self._post(self._index_done, stats)

    def _index_done(self, stats: Any) -> None:
        self.doc_count = getattr(stats, "indexed_files", None)
        self.chunk_count = getattr(stats, "indexed_chunks", None)
        self.ready = True
        self._refresh_header()
        self._set_status("준비 완료. 질문을 입력하세요.", False)

    def _index_failed(self, exc: Exception) -> None:
        self.ready = False
        self._set_status(f"색인 실패: {type(exc).__name__}: {exc} (Enter로 재시도)", False)

    # ---- 질문 ----
    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "top_k":
            self._apply_top_k(event.value)
            self.query_one("#question", Input).focus()
            return
        question = event.value.strip()
        if not self.ready:
            if self.status_text.startswith("색인 실패"):
                self._set_status("색인 중…", True)
                self.run_index()
            return
        if not question:
            self._set_status("질문이 비어 있습니다.", False)
            return
        self._apply_top_k(self.query_one("#top_k", Input).value)
        self.request_id += 1
        self._set_status(f"검색·답변 생성 중… (요청 {self.request_id})", True)
        self.run_answer(self.request_id, question, self.top_k)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "top_k":
            self._apply_top_k(event.value, quiet=True)

    def _apply_top_k(self, value: str, quiet: bool = False) -> None:
        try:
            k = int(value)
        except (TypeError, ValueError):
            k = 0
        if k <= 0:
            if not quiet:
                self._set_status("top_k는 양의 정수여야 합니다.", False)
            return
        if k != self.top_k:
            self.top_k = k
            self._refresh_header()

    @work(thread=True, group="answer")
    def run_answer(self, request_id: int, question: str, top_k: int) -> None:
        try:
            result = self._answer_fn(
                question,
                root=self.root,
                chunking=self.chunking,
                top_k=top_k,
                min_score=self.min_score,
                embedding=self.embedding,
                llm=self.llm,
                db_dir=self.db_dir,
            )
        except Exception as exc:  # noqa: BLE001
            self._post(self._answer_failed, request_id, exc)
            return
        self._post(self._answer_done, request_id, result)

    def _answer_done(self, request_id: int, result: QAResult) -> None:
        if request_id != self.request_id:
            return  # 오래된 요청의 늦은 결과는 무시
        self.result = result
        self.hits = list(result.hits)
        self.query_one("#answer", Static).update(
            f"{result.answer}\n— {result.route} · top_score={result.top_score:.4f}"
        )
        hits_view = self.query_one("#hits", ListView)
        hits_view.clear()
        for hit in self.hits:
            hits_view.append(ListItem(Label(hit_label(hit), markup=False)))
        self._show_source(0 if self.hits else None)
        if self.hits:
            hits_view.index = 0
        self._set_status(f"완료 (요청 {request_id}, 근거 {len(self.hits)}개)", False)

    def _answer_failed(self, request_id: int, exc: Exception) -> None:
        if request_id != self.request_id:
            return
        self._set_status(f"오류: {type(exc).__name__}: {exc} — 다시 입력하세요.", False)
        self.query_one("#question", Input).focus()

    def _post(self, fn: Callable[..., None], *args: Any) -> None:
        """워커 스레드 → 메인 루프. 종료 중이면 위젯을 갱신하지 않는다."""
        if not self.is_running or self._exit:
            return
        try:
            self.call_from_thread(self._guarded, fn, *args)
        except RuntimeError:
            pass

    def _guarded(self, fn: Callable[..., None], *args: Any) -> None:
        if self.is_running and not self._exit:
            fn(*args)

    # ---- 근거 선택 → 원문 ----
    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if event.list_view.id == "hits":
            self._show_source(event.list_view.index)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.list_view.id == "hits":
            self._show_source(event.list_view.index)

    def _show_source(self, index: Optional[int]) -> None:
        if index is None or not (0 <= index < len(self.hits)):
            self.source_text = ""
        else:
            hit = self.hits[index]
            self.source_text = hit.text
        self.query_one("#source", Static).update(self.source_text)
        self.query_one("#source_scroll", VerticalScroll).scroll_home(animate=False)

    def action_focus_question(self) -> None:
        self.query_one("#question", Input).focus()
