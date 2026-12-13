"""R5 유효성 검사: 끊긴 연결, 고립/미연결 노드 (DESIGN.md 5절)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from tflow.models import ValidationIssue


def iter_raw_links(connections: Any) -> Iterator[tuple[str, str, int, int, str]]:
    """원본 `connections` 를 (source, conn_type, output_index, input_index, target) 로 펼친다.

    n8n 은 빈 출력 포트를 `null` 로 저장하기도 하므로 형식이 어긋난 항목은 건너뛴다.
    """
    if not isinstance(connections, dict):
        return
    for source, by_type in connections.items():
        if not isinstance(by_type, dict):
            continue
        for conn_type, outputs in by_type.items():
            if not isinstance(outputs, list):
                continue
            for output_index, links in enumerate(outputs):
                if not isinstance(links, list):
                    continue
                for link in links:
                    if not isinstance(link, dict) or "node" not in link:
                        continue
                    input_index = link.get("index", 0)
                    yield (
                        source,
                        conn_type,
                        output_index,
                        input_index if isinstance(input_index, int) else 0,
                        link["node"],
                    )


def _is_start_type(node_type: str) -> bool:
    return node_type == "n8n-nodes-base.webhook" or "trigger" in node_type.lower()


def _is_sticky_note(node_type: str) -> bool:
    return node_type == "n8n-nodes-base.stickyNote" or "stickyNote" in node_type


def validate_workflow(raw_data: dict[str, Any]) -> list[ValidationIssue]:
    """원본 워크플로우 dict 를 검사해 경고 목록을 반환한다.

    1. 존재하지 않는 출발 노드 참조
    2. 존재하지 않는 대상 노드 참조
    3. 고립 노드(입출력 없음) / 미연결 실행 노드(시작 노드가 아닌데 main 입력 없음)
    """
    issues: list[ValidationIssue] = []
    raw_nodes = [n for n in raw_data.get("nodes", []) if isinstance(n, dict) and "name" in n]
    types = {n["name"]: str(n.get("type", "")) for n in raw_nodes}

    incoming: dict[str, int] = {name: 0 for name in types}
    incoming_main: dict[str, int] = {name: 0 for name in types}
    outgoing: dict[str, int] = {name: 0 for name in types}
    reported_sources: set[str] = set()

    for source, conn_type, _out_idx, _in_idx, target in iter_raw_links(raw_data.get("connections")):
        if source not in types:
            if source not in reported_sources:
                reported_sources.add(source)
                issues.append(
                    ValidationIssue(
                        "broken_source",
                        f"끊긴 연결: 출발 노드 '{source}'가 노드 목록에 존재하지 않습니다.",
                        node=source,
                    )
                )
            continue
        if target not in types:
            issues.append(
                ValidationIssue(
                    "broken_target",
                    f"끊긴 연결: '{source}' -> '{target}' (대상 노드 '{target}'가 존재하지 않습니다.)",
                    node=source,
                )
            )
            continue
        outgoing[source] += 1
        incoming[target] += 1
        if conn_type == "main":
            incoming_main[target] += 1

    for name, node_type in types.items():
        if _is_sticky_note(node_type):
            continue  # 메모용 노드는 연결이 없는 것이 정상이다
        short = node_type.split(".")[-1]
        if incoming[name] == 0 and outgoing[name] == 0:
            issues.append(
                ValidationIssue(
                    "isolated",
                    f"고립된 노드: '{name}' [{short}] 노드에 연결된 입출력 선이 없습니다.",
                    node=name,
                )
            )
        elif incoming_main[name] == 0 and not _is_start_type(node_type) and _has_main_role(
            name, raw_data.get("connections"), node_type
        ):
            issues.append(
                ValidationIssue(
                    "unconnected",
                    f"미연결 노드: '{name}' [{short}] 노드로 들어오는 연결이 없습니다.",
                    node=name,
                )
            )
    return issues


def _has_main_role(name: str, connections: Any, node_type: str) -> bool:
    """AI 보조 노드(모델/도구)는 main 입력이 없는 것이 정상이므로 제외한다."""
    if isinstance(connections, dict) and isinstance(connections.get(name), dict):
        if any(t != "main" for t in connections[name]):
            return False
    short = node_type.split(".")[-1]
    return not (short.startswith("lmChat") or short.endswith("Tool") or short.startswith("tool"))
