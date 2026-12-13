"""tflow 데이터 모델 (DESIGN.md 1절)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SubNode:
    """AI Agent에 연결된 하위 구성요소 (모델, 도구 등)"""

    name: str
    kind: str  # "model" ("ai_languageModel") | "tool" ("ai_tool") | 기타
    raw_connection_type: str  # "ai_languageModel" | "ai_tool" | "ai_memory" | "ai_outputParser"
    node_type: str  # 원본 노드의 type (예: "@n8n/n8n-nodes-langchain.lmChatOpenAi")
    summary: str = ""  # 핵심 설정 한 줄 요약 (예: "gpt-4.1-mini", "http://data-api:8800/faq")


@dataclass(frozen=True)
class Connection:
    """노드 간 연결(Connection/Edge) 단일 모델"""

    source: str  # 보내는 노드 이름
    target: str  # 받는 노드 이름
    connection_type: str  # "main" | "ai_languageModel" | "ai_tool" 등
    output_index: int  # source의 출력 포트 인덱스 (If: 0=true, 1=false / Switch: 0, 1, ...)
    input_index: int = 0  # target의 입력 포트 인덱스 (Merge 등에서 사용)
    branch_label: str = ""  # 분기 라벨 ("true", "false", Switch outputKey 등, 일반 연결은 "")


Edge = Connection  # 호환용 별칭


@dataclass
class Node:
    """n8n 워크플로우 개별 노드"""

    name: str
    node_type: str  # 예: "n8n-nodes-base.webhook", "@n8n/n8n-nodes-langchain.agent"
    type_version: float | int = 1
    parameters: dict[str, Any] = field(default_factory=dict)
    position: tuple[int, int] = (0, 0)
    credentials: dict[str, Any] = field(default_factory=dict)  # 주의: LLM 프롬프트 전달 절대 금지
    sub_nodes: list[SubNode] = field(default_factory=list)  # Agent 노드일 때 연결된 AI 모델/툴 목록

    @property
    def short_type(self) -> str:
        """표시용 짧은 타입명 (예: n8n-nodes-base.webhook -> webhook)"""
        return self.node_type.split(".")[-1]


@dataclass
class TreeNode:
    """main 흐름 트리 시각화를 위한 재귀 트리 노드"""

    node: Node
    branch_label: str = ""  # 부모에서 이 노드로 올 때의 분기 라벨 ("true", "false", "it" 등)
    is_reconvergent: bool = False  # 이미 방문한 노드(재수렴/순환) 여부 (True면 하위 전개 생략)
    children: list[TreeNode] = field(default_factory=list)


@dataclass(frozen=True)
class ValidationIssue:
    """R5 유효성 검사 결과 단건"""

    kind: str  # "broken_source" | "broken_target" | "isolated" | "unconnected"
    message: str  # 사용자에게 보여줄 경고 문구
    node: str = ""  # 문제와 관련된 노드 이름 (끊긴 연결이면 출발 노드)

    def __str__(self) -> str:
        return self.message


@dataclass
class Workflow:
    """파싱된 워크플로우 전체 모델"""

    name: str
    nodes: dict[str, Node]  # key: node.name (정의 순서 유지)
    edges: list[Edge]  # 유효한 연결 (main + ai_*). 끊긴 연결은 warnings 로만 보고한다
    warnings: list[str] = field(default_factory=list)  # R5 유효성 검사 경고 메시지 목록
    issues: list[ValidationIssue] = field(default_factory=list)  # warnings 의 구조화 버전

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @property
    def main_edges(self) -> list[Edge]:
        return [e for e in self.edges if e.connection_type == "main"]

    @property
    def ai_edges(self) -> list[Edge]:
        return [e for e in self.edges if e.connection_type != "main"]
