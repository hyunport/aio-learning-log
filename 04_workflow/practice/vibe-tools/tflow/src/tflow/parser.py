"""워크플로우 JSON 파싱, AI SubNode 추출, 실행 트리 생성 (DESIGN.md 2절)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tflow.models import Connection, Edge, Node, SubNode, TreeNode, Workflow
from tflow.validator import iter_raw_links, validate_workflow

_KIND_BY_CONNECTION = {"ai_languageModel": "model", "ai_tool": "tool"}
_KIND_ORDER = {"model": 0, "tool": 1}


def parse_workflow(path: str | Path) -> Workflow:
    """JSON 파일을 읽어 Node, Edge, SubNode 매핑 및 R5 경고 검사를 마친 Workflow 를 반환한다."""
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("워크플로우 JSON 최상위는 객체여야 합니다.")
    return parse_workflow_data(raw, default_name=path.stem)


def parse_workflow_data(raw: dict[str, Any], default_name: str = "workflow") -> Workflow:
    """이미 읽어 둔 dict 로부터 Workflow 를 만든다."""
    nodes: dict[str, Node] = {}
    for item in raw.get("nodes", []):
        if not isinstance(item, dict) or "name" not in item:
            continue
        position = item.get("position") or [0, 0]
        nodes[item["name"]] = Node(
            name=item["name"],
            node_type=str(item.get("type", "")),
            type_version=item.get("typeVersion", 1),
            parameters=item.get("parameters") or {},
            position=(int(position[0]), int(position[1])) if len(position) >= 2 else (0, 0),
            credentials=item.get("credentials") or {},
        )

    edges: list[Edge] = []
    for source, conn_type, out_idx, in_idx, target in iter_raw_links(raw.get("connections")):
        if source not in nodes or target not in nodes:
            continue  # 끊긴 연결은 validator 가 경고로 보고한다
        label = get_branch_label(nodes[source], out_idx) if conn_type == "main" else ""
        edges.append(Connection(source, target, conn_type, out_idx, in_idx, label))

    extract_subnodes(nodes, edges)

    issues = validate_workflow(raw)
    return Workflow(
        name=str(raw.get("name") or default_name),
        nodes=nodes,
        edges=edges,
        warnings=[i.message for i in issues],
        issues=issues,
    )


def extract_subnodes(nodes: dict[str, Node], edges: list[Edge]) -> None:
    """ai_* 연결의 보조 노드(source)를 대상 Agent(target)의 sub_nodes 에 채운다.

    model 을 먼저, tool 을 그다음, 나머지는 연결 정의 순서대로 배치한다.
    """
    for node in nodes.values():
        node.sub_nodes = []
    for edge in edges:
        if edge.connection_type == "main":
            continue
        sub = nodes[edge.source]
        nodes[edge.target].sub_nodes.append(
            SubNode(
                name=sub.name,
                kind=_KIND_BY_CONNECTION.get(edge.connection_type, edge.connection_type.removeprefix("ai_")),
                raw_connection_type=edge.connection_type,
                node_type=sub.node_type,
                summary=_summarize_subnode(sub),
            )
        )
    for node in nodes.values():
        node.sub_nodes.sort(key=lambda s: _KIND_ORDER.get(s.kind, 2))  # stable


def _summarize_subnode(sub: Node) -> str:
    params = sub.parameters
    model = params.get("model")
    if isinstance(model, dict):
        model = model.get("value")
    if isinstance(model, str) and model:
        return model
    url = params.get("url")
    if isinstance(url, str) and url:
        url = url.removeprefix("=")
        return url if len(url) <= 60 else url[:59] + "…"
    return ""


def _is_ai_helper(node: Node, edges: list[Edge]) -> bool:
    short = node.short_type
    if short.startswith("lmChat") or short.endswith("Tool") or short.startswith("tool"):
        return True
    return any(e.source == node.name and e.connection_type != "main" for e in edges)


def find_start_nodes(workflow: Workflow) -> list[Node]:
    """main 트리의 루트가 될 시작 노드 목록을 반환한다."""
    primary = [
        n
        for n in workflow.nodes.values()
        if n.node_type == "n8n-nodes-base.webhook" or "trigger" in n.node_type.lower()
    ]
    if primary:
        return primary
    has_incoming = {e.target for e in workflow.main_edges}
    has_any_edge = {e.source for e in workflow.edges} | {e.target for e in workflow.edges}
    return [
        n
        for n in workflow.nodes.values()
        if n.name not in has_incoming
        and n.name in has_any_edge  # 고립 노드 제외
        and not _is_ai_helper(n, workflow.edges)
    ]


def get_branch_label(source_node: Node, output_index: int) -> str:
    """If/Switch 노드의 출력 포트 인덱스에 대응하는 분기 라벨을 반환한다."""
    short = source_node.short_type
    if source_node.node_type == "n8n-nodes-base.if" or short == "if":
        return {0: "true", 1: "false"}.get(output_index, f"out:{output_index}")
    if source_node.node_type == "n8n-nodes-base.switch" or short == "switch":
        rules = source_node.parameters.get("rules")
        values = rules.get("values", []) if isinstance(rules, dict) else []
        if not isinstance(values, list):
            values = []
        if output_index < len(values):
            rule = values[output_index]
            if isinstance(rule, dict):
                key = rule.get("outputKey")
                if isinstance(key, str) and key:
                    return key
                right = _first_right_value(rule)
                if right:
                    return right
            return f"case {output_index}"
        if output_index == len(values):
            return "fallback"
        return f"out:{output_index}"
    return ""


def _first_right_value(rule: dict[str, Any]) -> str:
    conds = rule.get("conditions")
    items = conds.get("conditions", []) if isinstance(conds, dict) else []
    for cond in items if isinstance(items, list) else []:
        if isinstance(cond, dict) and cond.get("rightValue") not in (None, ""):
            return str(cond["rightValue"])
    return ""


def build_execution_trees(workflow: Workflow) -> list[TreeNode]:
    """시작 노드들로부터 main 연결을 따라가며 재수렴 방지가 적용된 TreeNode 루트 목록을 생성한다."""
    visited: set[str] = set()
    return [_build(workflow, start.name, "", visited, _outgoing_index(workflow)) for start in find_start_nodes(workflow)]


def build_execution_tree(
    workflow: Workflow, start: Node | str, visited: set[str] | None = None
) -> TreeNode:
    """단일 시작 노드로부터 트리를 만든다. visited 를 공유하면 여러 트리 간 재수렴도 방지된다."""
    name = start if isinstance(start, str) else start.name
    return _build(workflow, name, "", visited if visited is not None else set(), _outgoing_index(workflow))


def _outgoing_index(workflow: Workflow) -> dict[str, list[Edge]]:
    index: dict[str, list[Edge]] = {}
    for edge in workflow.main_edges:
        index.setdefault(edge.source, []).append(edge)
    for edges in index.values():
        edges.sort(key=lambda e: e.output_index)  # stable: 같은 포트 안에서는 정의 순서
    return index


def _build(
    workflow: Workflow,
    name: str,
    label: str,
    visited: set[str],
    outgoing: dict[str, list[Edge]],
) -> TreeNode:
    node = workflow.nodes[name]
    if name in visited:
        return TreeNode(node=node, branch_label=label, is_reconvergent=True)
    visited.add(name)
    tree = TreeNode(node=node, branch_label=label)
    for edge in outgoing.get(name, []):
        tree.children.append(_build(workflow, edge.target, edge.branch_label, visited, outgoing))
    return tree


def extract_important_settings(node: Node) -> dict[str, str]:
    """노드 종류에 맞는 핵심 설정 키-값 사전을 반환한다 (TUI 상세창 및 LLM 컨텍스트용).

    credentials 는 절대 포함하지 않는다.
    """
    p = node.parameters
    short = node.short_type
    out: dict[str, str] = {}

    def put(key: str, value: Any) -> None:
        if value not in (None, "", [], {}):
            out[key] = str(value)

    if short == "webhook":
        put("httpMethod", p.get("httpMethod", "GET"))
        put("path", p.get("path"))
        put("responseMode", p.get("responseMode"))
    elif short == "if":
        conds = (p.get("conditions") or {}).get("conditions", [])
        put("conditions", "; ".join(_describe_condition(c) for c in conds if isinstance(c, dict)))
    elif short == "switch":
        values = (p.get("rules") or {}).get("values", [])
        parts = [
            f"{get_branch_label(node, i)}: {_first_right_value(r) or '-'}"
            for i, r in enumerate(values)
            if isinstance(r, dict)
        ]
        put("rules", f"{len(parts)} branches" + (f" ({'; '.join(parts)})" if parts else ""))
    elif short == "agent":
        put("text", p.get("text"))
        put("systemMessage", str((p.get("options") or {}).get("systemMessage", ""))[:120])
        put("model", ", ".join(s.name for s in node.sub_nodes if s.kind == "model"))
        put("tools", ", ".join(s.name for s in node.sub_nodes if s.kind == "tool"))
    elif short.startswith("lmChat"):
        model = p.get("model")
        put("model", model.get("value") if isinstance(model, dict) else model)
        put("temperature", (p.get("options") or {}).get("temperature"))
    elif short in ("httpRequestTool", "httpRequest"):
        put("toolDescription", p.get("toolDescription"))
        put("method", p.get("method", "GET"))
        put("url", p.get("url"))
    elif short == "code":
        lines = str(p.get("jsCode", "")).splitlines()
        put("jsCode", "\n".join(lines[:5]))
    elif short == "set":
        assigns = (p.get("assignments") or {}).get("assignments", [])
        put("assignments", ", ".join(f"{a.get('name')}={a.get('value')}" for a in assigns if isinstance(a, dict)))
    elif short == "merge":
        put("numberInputs", p.get("numberInputs"))
    elif short == "aggregate":
        put("aggregate", p.get("aggregate"))
        put("destinationFieldName", p.get("destinationFieldName"))
    elif short == "respondToWebhook":
        put("respondWith", p.get("respondWith"))
        put("responseBody", p.get("responseBody"))
        put("responseCode", (p.get("options") or {}).get("responseCode"))
    return out


def _describe_condition(cond: dict[str, Any]) -> str:
    op = cond.get("operator")
    op_name = op.get("operation", "") if isinstance(op, dict) else str(op or "")
    return " ".join(str(x) for x in (cond.get("leftValue", ""), op_name, cond.get("rightValue", "")) if x != "")
