"""R6/R2/R3/R5: Textual 2분할 TUI (DESIGN.md 7.2)."""

from __future__ import annotations

from pathlib import Path

from rich.markup import escape
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Footer, Header, Static, Tree

from tflow.explainer import NodeExplainer, OpenAIExplainer
from tflow.models import Node, TreeNode, Workflow
from tflow.parser import build_execution_trees, extract_important_settings
from tflow.renderer import RECONVERGENT_MARK, write_markdown

_BROKEN_KINDS = {"broken_source", "broken_target"}


def tree_label(tree: TreeNode) -> str:
    text = f"{escape(tree.node.name)} [dim]\\[{escape(tree.node.short_type)}][/dim]"
    if tree.branch_label:
        text = f"[b cyan]({escape(tree.branch_label)})[/] {text}"
    if tree.is_reconvergent:
        text += f" [yellow]{RECONVERGENT_MARK}[/]"
    return text


def format_node_detail(node: Node, workflow: Workflow) -> str:
    """우측 패널의 기본 정보(AI 호출 없음)를 Rich markup 문자열로 만든다. credentials 는 읽지 않는다."""
    lines = [f"[b]{escape(node.name)}[/b]", f"종류: {escape(node.short_type)}  [dim]({escape(node.node_type)})[/dim]"]

    if node.sub_nodes:
        lines += ["", "[b]연결된 모델 / 도구[/b]"]
        for s in node.sub_nodes:
            extra = f" ({escape(s.summary)})" if s.summary else ""
            lines.append(f"  ◇ {escape(s.kind)}: {escape(s.name)}{extra}")

    settings = extract_important_settings(node)
    lines += ["", "[b]중요한 설정[/b]"]
    if settings:
        for key, value in settings.items():
            first, *rest = value.splitlines() or [""]
            lines.append(f"  {escape(key)}: {escape(first)}")
            lines.extend(f"    {escape(r)}" for r in rest)
    else:
        lines.append("  (표시할 설정 없음)")

    incoming = [e.source for e in workflow.main_edges if e.target == node.name]
    outgoing = [
        f"{e.target} ({e.branch_label})" if e.branch_label else e.target
        for e in workflow.main_edges
        if e.source == node.name
    ]
    if incoming or outgoing:
        lines += ["", "[b]흐름[/b]"]
        if incoming:
            lines.append("  이전: " + escape(", ".join(incoming)))
        if outgoing:
            lines.append("  다음: " + escape(", ".join(outgoing)))
    return "\n".join(lines)


class TflowApp(App[None]):
    TITLE = "tflow"
    CSS = """
    #warnings { padding: 0 1; height: auto; max-height: 8; display: none; }
    #warnings.warn { background: #6b5b00; color: #fff3b0; display: block; }
    #warnings.error { background: #7a1f1f; color: #ffe0e0; display: block; }
    #tree { width: 1fr; border: round $primary; }
    #detail-box { width: 1fr; border: round $secondary; padding: 0 1; }
    """
    BINDINGS = [
        Binding("q", "quit", "종료"),
        Binding("m", "save_markdown", "Mermaid .md 저장"),
    ]

    def __init__(
        self,
        workflow: Workflow,
        source_path: str | Path,
        explainer: NodeExplainer | None = None,
    ) -> None:
        super().__init__()
        self.workflow = workflow
        self.source_path = Path(source_path)
        self.explainer: NodeExplainer = explainer if explainer is not None else OpenAIExplainer()
        self._current: str | None = None
        self.sub_title = (
            f"{workflow.name} · 노드 {workflow.node_count} · 연결 {workflow.edge_count}"
        )

    # -- 화면 구성
    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(self._warning_text(), id="warnings", classes=self._warning_class())
        with Horizontal():
            yield Tree(self.workflow.name, id="tree")
            with VerticalScroll(id="detail-box"):
                yield Static("", id="detail")
        yield Footer()

    def _warning_class(self) -> str:
        issues = self.workflow.issues
        if not issues:
            return ""
        return "error" if any(i.kind in _BROKEN_KINDS for i in issues) else "warn"

    def _warning_text(self) -> str:
        if not self.workflow.warnings:
            return ""
        rows = [f"⚠ 경고 {len(self.workflow.warnings)}건"]
        rows += [f"  • {escape(w)}" for w in self.workflow.warnings]
        return "\n".join(rows)

    def on_mount(self) -> None:
        tree = self.query_one("#tree", Tree)
        tree.root.expand()
        for root in build_execution_trees(self.workflow):
            self._add(tree.root, root)
        self._show_summary()
        tree.focus()

    def _add(self, parent, tree_node: TreeNode) -> None:
        node = tree_node.node
        sub = [(s, self.workflow.nodes.get(s.name)) for s in node.sub_nodes] if not tree_node.is_reconvergent else []
        if not tree_node.children and not sub:
            parent.add_leaf(tree_label(tree_node), data=node)
            return
        branch = parent.add(tree_label(tree_node), data=node, expand=True)
        for s, sub_node in sub:
            summary = f" ({escape(s.summary)})" if s.summary else ""
            branch.add_leaf(f"[magenta]◇ {escape(s.kind)}[/]: {escape(s.name)}{summary}", data=sub_node)
        for child in tree_node.children:
            self._add(branch, child)

    # -- 상세 패널
    def _show_summary(self) -> None:
        self._current = None
        wf = self.workflow
        self.query_one("#detail", Static).update(
            f"[b]{escape(wf.name)}[/b]\n노드 {wf.node_count}개 · 연결 {wf.edge_count}개 "
            f"(main {len(wf.main_edges)}, AI {len(wf.ai_edges)})\n\n왼쪽에서 노드를 선택하세요."
        )

    def on_tree_node_highlighted(self, event: Tree.NodeHighlighted) -> None:
        node = event.node.data
        if not isinstance(node, Node):
            self._show_summary()
            return
        self._current = node.name
        base = format_node_detail(node, self.workflow)
        self.query_one("#detail", Static).update(base + "\n\n[b]하는 일[/b]\n  요약 중…")
        self._explain(node, base)

    @work(thread=True, exclusive=True)
    def _explain(self, node: Node, base: str) -> None:
        text = self.explainer.explain(node, self.workflow)
        self.call_from_thread(self._apply_explanation, node.name, base, text)

    def _apply_explanation(self, name: str, base: str, text: str) -> None:
        if name != self._current:  # 그 사이 다른 노드로 이동했으면 버린다
            return
        body = text.removeprefix("하는 일:").strip()
        self.query_one("#detail", Static).update(base + f"\n\n[b]하는 일[/b]\n  {escape(body)}")

    # -- 액션
    def action_save_markdown(self) -> None:
        try:
            paths = write_markdown(self.workflow, self.source_path)
        except OSError as exc:
            self.notify(f"저장 실패: {exc}", severity="error")
            return
        self.notify("Mermaid 저장: " + ", ".join(p.name for p in paths) + "\n" + "\n".join(str(p) for p in paths))
