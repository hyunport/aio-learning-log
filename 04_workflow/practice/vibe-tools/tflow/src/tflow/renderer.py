"""텍스트 트리 렌더러와 Mermaid 마크다운 생성기 (DESIGN.md 4절)."""

from __future__ import annotations

import re
from pathlib import Path

from tflow.models import SubNode, TreeNode, Workflow
from tflow.parser import build_execution_trees

RECONVERGENT_MARK = "↩ (이미 표시됨)"
_SAFE_EDGE_LABEL = re.compile(r"^[\w \-:.]+$")


def format_subnode(sub: SubNode) -> str:
    text = f"◇ {sub.kind}: {sub.name}"
    return f"{text} ({sub.summary})" if sub.summary else text


def _format_tree_node(tree: TreeNode) -> str:
    text = f"{tree.node.name} [{tree.node.short_type}]"
    if tree.branch_label:
        text = f"({tree.branch_label}) {text}"
    if tree.is_reconvergent:
        text += f" {RECONVERGENT_MARK}"
    return text


def render_ascii_tree(workflow: Workflow, trees: list[TreeNode] | None = None) -> str:
    """main 실행 흐름을 들여쓰기 텍스트 트리로 그린다. Agent 의 모델/툴은 ◇ 로 구분 표시한다."""
    if trees is None:
        trees = build_execution_trees(workflow)
    lines: list[str] = []

    def walk(tree: TreeNode, prefix: str) -> None:
        extras: list[str] = []
        if not tree.is_reconvergent:
            extras = [format_subnode(s) for s in tree.node.sub_nodes]
        pad = prefix + ("│   " if tree.children else "    ")
        lines.extend(pad + e for e in extras)
        for i, child in enumerate(tree.children):
            last = i == len(tree.children) - 1
            lines.append(f"{prefix}{'└── ' if last else '├── '}{_format_tree_node(child)}")
            walk(child, prefix + ("    " if last else "│   "))

    for root in trees:
        lines.append(_format_tree_node(root))
        walk(root, "")
    if not lines:
        lines.append("(시작 노드를 찾지 못했습니다)")
    return "\n".join(lines)


def _escape_label(text: str) -> str:
    return (
        text.replace("&", "#amp;")
        .replace('"', "#quot;")
        .replace("<", "#lt;")
        .replace(">", "#gt;")
    )


def _edge_label(text: str) -> str:
    if _SAFE_EDGE_LABEL.match(text):
        return text
    return '"' + _escape_label(text) + '"'


def generate_mermaid(workflow: Workflow) -> str:
    """Mermaid flowchart 본문(코드블록 안쪽)을 생성한다. 노드 ID 는 n0, n1, ... 로 정규화한다."""
    ids = {name: f"n{i}" for i, name in enumerate(workflow.nodes)}
    lines = ["flowchart TD"]
    for name, node in workflow.nodes.items():
        lines.append(f'    {ids[name]}["{_escape_label(name)}<br/>[{_escape_label(node.short_type)}]"]')
    for edge in workflow.edges:
        src, dst = ids[edge.source], ids[edge.target]
        if edge.connection_type == "main":
            arrow = f"{src} -->|{_edge_label(edge.branch_label)}| {dst}" if edge.branch_label else f"{src} --> {dst}"
        else:
            kind = {"ai_languageModel": "model", "ai_tool": "tool"}.get(
                edge.connection_type, edge.connection_type.removeprefix("ai_")
            )
            arrow = f"{src} -.->|{_edge_label(kind)}| {dst}"
        lines.append(f"    {arrow}")
    return "\n".join(lines)


def generate_mermaid_markdown(workflow: Workflow, source_name: str = "") -> str:
    """워크플로우 요약, 경고, Mermaid 흐름도를 담은 마크다운 문서를 생성한다."""
    out = [f"# {workflow.name}", ""]
    if source_name:
        out.append(f"- **파일**: `{source_name}`")
    out.append(f"- **노드 수**: {workflow.node_count}개")
    out.append(
        f"- **연결 수**: {workflow.edge_count}개 "
        f"(main {len(workflow.main_edges)}개, AI {len(workflow.ai_edges)}개)"
    )
    out.append("")
    if workflow.warnings:
        out.append("## 경고")
        out.extend(f"- ⚠️ {w}" for w in workflow.warnings)
        out.append("")
    out += ["## 흐름도", "", "```mermaid", generate_mermaid(workflow), "```", ""]
    return "\n".join(out)


def write_markdown(workflow: Workflow, source_path: str | Path) -> list[Path]:
    """`<파일명>.md` 를 입력 파일 옆에 쓰고, 다른 디렉토리라면 현재 작업 디렉토리에도 쓴다.

    쓴 경로 목록을 반환한다 (DESIGN.md 4.1).
    """
    source = Path(source_path)
    content = generate_mermaid_markdown(workflow, source.name)
    targets = [source.resolve().with_name(source.name + ".md")]
    cwd_target = Path.cwd() / f"{source.name}.md"
    if cwd_target not in targets:
        targets.append(cwd_target)
    for target in targets:
        target.write_text(content, encoding="utf-8")
    return targets
