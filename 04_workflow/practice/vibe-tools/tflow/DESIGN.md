# tflow 아키텍처 및 인터페이스 설계서 (DESIGN.md)

본 문서는 `SPEC.md`의 요구사항(R1~R6 및 숨은 요구)을 바탕으로 개발자(`agy1`)가 즉시 구현할 수 있도록 정의한 데이터 모델, 파서/그래프 탐색 인터페이스, Mermaid 변환 규칙, 유효성 검사 및 TUI/LLM 연동 명세입니다.

---

## 0. 패키지 모듈 구조 (`src/tflow/`)

```text
src/tflow/
├── __init__.py      # CLI 진입점 (main 함수, argparse 처리)
├── models.py        # 1절: Workflow, Node, Edge, SubNode, TreeNode 등 dataclass 정의
├── parser.py        # 2~3절: JSON 파싱, 그래프/트리 탐색, AI SubNode 추출, 핵심 설정 요약
├── validator.py     # 5절: R5 끊긴 연결 및 고립 노드 유효성 검사
├── renderer.py      # 4절: 텍스트 트리 렌더러 및 Mermaid 마크다운(.md) 생성기
├── explainer.py     # R3: LLM 한국어 요약기 (Protocol 인터페이스, Credential 격리, 해시 캐시)
└── tui.py           # R6: Textual 기반 2분할 TUI 애플리케이션
```

---

## 1. 노드 및 엣지 데이터 모델 (`models.py`)

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SubNode:
    """AI Agent에 연결된 하위 구성요소 (모델, 도구 등)"""
    name: str
    kind: str                  # "model" ("ai_languageModel") | "tool" ("ai_tool") | 기타
    raw_connection_type: str   # "ai_languageModel" | "ai_tool" | "ai_memory" | "ai_outputParser"
    node_type: str             # 원본 노드의 type (예: "@n8n/n8n-nodes-langchain.lmChatOpenAi")
    summary: str = ""          # 핵심 설정 한 줄 요약 (예: "gpt-4.1-mini", "http://data-api:8800/faq")


@dataclass(frozen=True)
class Connection:
    """노드 간 연결(Connection/Edge) 단일 모델"""
    source: str                # 보내는 노드 이름
    target: str                # 받는 노드 이름
    connection_type: str       # "main" | "ai_languageModel" | "ai_tool" 등
    output_index: int          # source의 출력 포트 인덱스 (If: 0=true, 1=false / Switch: 0, 1, ...)
    input_index: int = 0       # target의 입력 포트 인덱스 (Merge 등에서 사용)
    branch_label: str = ""     # 분기 라벨 ("true", "false", Switch outputKey 등, 일반 연결은 "")

Edge = Connection              # 호환용 별칭


@dataclass
class Node:
    """n8n 워크플로우 개별 노드"""
    name: str
    node_type: str             # 예: "n8n-nodes-base.webhook", "@n8n/n8n-nodes-langchain.agent"
    type_version: float | int = 1
    parameters: dict[str, Any] = field(default_factory=dict)
    position: tuple[int, int] = (0, 0)
    credentials: dict[str, Any] = field(default_factory=dict)  # 주의: LLM 프롬프트 전달 절대 금지
    sub_nodes: list[SubNode] = field(default_factory=list)     # Agent 노드일 때 연결된 AI 모델/툴 목록

    @property
    def short_type(self) -> str:
        """표시용 짧은 타입명 반환
        - n8n-nodes-base.webhook -> webhook
        - n8n-nodes-base.if -> if
        - n8n-nodes-base.switch -> switch
        - n8n-nodes-base.code -> code
        - n8n-nodes-base.set -> set
        - n8n-nodes-base.merge -> merge
        - n8n-nodes-base.aggregate -> aggregate
        - n8n-nodes-base.httpRequest -> httpRequest
        - n8n-nodes-base.httpRequestTool -> tool
        - n8n-nodes-base.respondToWebhook -> respondToWebhook
        - @n8n/n8n-nodes-langchain.agent -> agent
        - @n8n/n8n-nodes-langchain.lmChatOpenAi -> lmChatOpenAi
        """
        raw = self.node_type.split(".")[-1]
        return raw


@dataclass
class TreeNode:
    """main 흐름 트리 시각화를 위한 재귀 트리 노드"""
    node: Node
    branch_label: str = ""             # 부모에서 이 노드로 올 때의 분기 라벨 ("true", "false", "it" 등)
    is_reconvergent: bool = False      # 이미 방문한 노드(재수렴/순환) 여부 (True면 하위 전개 생략)
    children: list[TreeNode] = field(default_factory=list)


@dataclass
class Workflow:
    """파싱된 워크플로우 전체 모델"""
    name: str
    nodes: dict[str, Node]             # key: node.name (정의 순서 유지)
    edges: list[Edge]                  # 모든 연결 (main + ai_* 포함, 깨진 연결의 edge도 포함 가능)
    warnings: list[str] = field(default_factory=list)  # R5 유효성 검사 경고 메시지 목록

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
```

### 참조 데이터 수치 기준 (테스트 검증용)
| 파일 | `node_count` | `edge_count` | 세부 내역 |
| --- | :---: | :---: | --- |
| `agents/meeting-agent.json` | 7 | 6 | `main` 5개, `ai_languageModel` 1개 |
| `agents/it-agent.json` | 14 | 14 | `main` 11개, `ai_languageModel` 1개, `ai_tool` 2개 |
| `reference/lab03-example2-isolated.json` | 18 | 20 | `main` 19개, `ai_languageModel` 1개 |

---

## 2. 그래프 탐색 인터페이스 (`parser.py`)

### 2.1 핵심 함수 시그니처

```python
from pathlib import Path
from tflow.models import Workflow, Node, TreeNode

def parse_workflow(path: str | Path) -> Workflow:
    """JSON 파일을 읽어 Node, Edge, SubNode 매핑 및 R5 경고 검사를 마친 Workflow 객체를 반환한다."""

def find_start_nodes(workflow: Workflow) -> list[Node]:
    """main 트리의 루트가 될 시작 노드 목록을 반환한다."""

def build_execution_trees(workflow: Workflow) -> list[TreeNode]:
    """시작 노드들로부터 main 연결을 따라가며 재수렴 방지가 적용된 TreeNode 루트 목록을 생성한다."""

def get_branch_label(source_node: Node, output_index: int) -> str:
    """If/Switch 노드의 출력 포트 인덱스에 대응하는 분기 라벨을 반환한다."""

def extract_important_settings(node: Node) -> dict[str, str]:
    """노드 종류(type)에 맞는 핵심 설정 키-값 사전을 반환한다 (TUI 상세창 및 LLM 컨텍스트용)."""
```

### 2.2 시작 노드(Root) 탐색 규칙 (`find_start_nodes`)
1. **1순위**: `node.node_type == "n8n-nodes-base.webhook"` 또는 `"trigger"`가 `node_type.lower()`에 포함된 노드.
2. **2순위 (Fallback)**: 위 노드가 없을 경우, 일반 실행 노드(AI 하위 노드인 `lmChat*`, `*Tool`, `tool*` 제외) 중 들어오는 `main` 엣지(`target == node.name`)가 하나도 없는 노드(in-degree == 0). (`nodes` 배열 정의 순서 유지)
3. **고립 노드 제외**: 들어오는 연결과 나가는 연결이 모두 없는 완전 고립 노드는 루트 트리 시작점에서 제외하거나 단독 노드로 처리하되, R5 경고 대상으로 분류한다.

### 2.3 If / Switch 분기 라벨링 인덱스 매핑 (`get_branch_label`)
n8n의 `connections[source]["main"]`은 2차원 배열 `list[list[dict]]` 구조이며, **바깥 배열의 인덱스(`output_index`)** 가 출력 포트 번호다.

1. **If 노드 (`n8n-nodes-base.if`)**:
   - `output_index == 0` → `"true"`
   - `output_index == 1` → `"false"`
   - 그 외 인덱스 → `f"out:{output_index}"`
2. **Switch 노드 (`n8n-nodes-base.switch`)**:
   - `parameters.get("rules", {}).get("values", [])` 리스트를 조회한다.
   - `output_index < len(values)` 일 때:
     - 해당 rule 객체의 `outputKey`(존재 및 비어있지 않을 때)를 우선 사용한다.
       - 예: `lab03-example2-isolated.json`의 `Route by type` → 인덱스 `0: "it"`, `1: "meeting"`, `2: "other"`, `3: "needs input"`
     - `outputKey`가 없으면 rule 내부 조건의 `rightValue` 또는 `f"case {output_index}"`로 폴백한다.
   - `output_index >= len(values)` (fallback 출력 포트 등) → `"fallback"` 또는 `f"out:{output_index}"`
3. **그 외 일반 노드**:
   - 분기 라벨 없음 (`""`).

### 2.4 재수렴(Reconvergence) 및 순환(Loop) 방지 로직 (`build_execution_trees`)
워크플로우에서 분기된 흐름이 `Send result`(`it-agent.json`)나 `Collect results`(`lab03-example2-isolated.json`의 Merge 노드)로 다시 모일 때 하위 트리가 중복 출력되거나 무한 루프에 빠지는 것을 막는다.

- **전역 방문 집합 (`visited: set[str]`)**:
  - `build_execution_trees` 호출 시 `visited: set[str] = set()`을 생성한다.
  - 노드를 처음 방문할 때(`node.name not in visited`):
    - `visited.add(node.name)`에 등록한다.
    - `TreeNode(node=node, branch_label=branch_label, is_reconvergent=False)`를 생성하고, `main` 출력 엣지들을 순서대로(`output_index` 오름차순) 따라가며 자식 `TreeNode`를 재귀 생성한다.
  - 이미 방문한 노드를 다시 만났을 때(`node.name in visited`):
    - `TreeNode(node=node, branch_label=branch_label, is_reconvergent=True, children=[])`를 생성하여 반환하고 **하위 탐색을 즉시 중단**한다.
    - 텍스트 트리 및 TUI 표시 시: 노드 이름 뒤에 `↩ (이미 표시됨)` 또는 `↪ [재수렴]` 표기를 붙여 재수렴 지점임을 명확히 나타낸다.

---

## 3. Agent 노드의 AI 모델 및 AI 툴 분리 추출 명세

### 3.1 n8n의 AI 연결 방향 주의사항
n8n JSON에서 AI 보조 노드(Model, Tool)는 **보조 노드가 `source`이고 Agent 노드가 `target`** 이다.
```json
"OpenAI chat model": {
  "ai_languageModel": [[{ "node": "IT help agent", "type": "ai_languageModel", "index": 0 }]]
},
"Search FAQ": {
  "ai_tool": [[{ "node": "IT help agent", "type": "ai_tool", "index": 0 }]]
}
```
- 즉, `Edge.source`는 `"OpenAI chat model"` 또는 `"Search FAQ"`이고, `Edge.target`이 `"IT help agent"`이다.

### 3.2 추출 및 매핑 규칙
1. `connections` 파싱 시 `connection_type != "main"` 인 연결(예: `ai_languageModel`, `ai_tool`, `ai_memory`, `ai_outputParser`)은 `main` 실행 트리에 포함하지 않는다.
2. 대신 대상 Agent 노드(`target_node = workflow.nodes[edge.target]`)의 `sub_nodes` 리스트에 `SubNode` 객체를 추가한다:
   - `connection_type == "ai_languageModel"` → `kind = "model"`
   - `connection_type == "ai_tool"` → `kind = "tool"`
   - 정렬 순서: `model`을 먼저 배치하고, 그 다음 `tool`을 연결 정의 순으로 배치한다.
3. **표시 형식 (R2)**:
   - 텍스트 트리 및 TUI 트리에서 Agent 노드 바로 아래에 일반 흐름(`▼`)과 구분되는 기호(`◇`)로 표시한다:
     - `◇ model: OpenAI chat model (gpt-4.1-mini)`
     - `◇ tool: Search FAQ, Get ticket` (또는 개별 줄 `◇ tool  Search FAQ`)
   - AI 모델/툴 노드는 시작 노드(`find_start_nodes`) 후보에서 제외하여 루트 트리에 중복 등장하지 않게 한다. (단, TUI에서 하위 항목 클릭 시 또는 상세 정보 조회 시 해당 노드의 설정 확인 가능)

### 3.3 노드 종류별 핵심 설정 추출 규칙 (`extract_important_settings`)

| 노드 종류 (`node.type`) | 추출할 핵심 설정 항목 | 예시 (`it-agent.json` 기준) |
| --- | --- | --- |
| `n8n-nodes-base.webhook` | `httpMethod`, `path`, `responseMode` | `POST /it-agent (responseNode)` |
| `n8n-nodes-base.if` | `conditions.conditions` 요약 (`leftValue`, `operator.operation`, `rightValue`) | `{{ $json.body.question }} string.notEmpty` |
| `n8n-nodes-base.switch` | `rules.values`의 각 `outputKey` 및 조건 요약 | `it, meeting, other, needs input (4 branches)` |
| `@n8n/n8n-nodes-langchain.agent` | `text`(프롬프트), `options.systemMessage`(지시문 앞 120자), 연결된 `model` 목록, `tool` 목록 | 모델: `OpenAI chat model`, Tool: `Search FAQ, Get ticket`, 지시문 요약 |
| `@n8n/n8n-nodes-langchain.lmChatOpenAi` | `model.value` (또는 문자열), `options.temperature` | `model: gpt-4.1-mini, temp: 0` |
| `n8n-nodes-base.httpRequestTool` | `toolDescription`, `method`(기본 GET), `url` | `GET http://data-api:8800/faq` + 설명 |
| `n8n-nodes-base.httpRequest` | `method`(기본 GET), `url` | `POST http://localhost:5678/webhook/it-agent` |
| `n8n-nodes-base.code` | `jsCode` 첫 3~5줄 요약 | 코드 앞부분 스니펫 |
| `n8n-nodes-base.set` | `assignments.assignments`의 `name = value` 목록 | `route='자동 답변', answer={{ $json.answer }}, ...` |
| `n8n-nodes-base.merge` | `numberInputs` | `inputs: 4` |
| `n8n-nodes-base.aggregate` | `aggregate`, `destinationFieldName` | `aggregateAllItemData -> results` |
| `n8n-nodes-base.respondToWebhook` | `respondWith`, `responseBody`, `options.responseCode` | `json: {{ $json }} (200)` 또는 `400` |

---

## 4. Mermaid 변환 규칙 (`renderer.py`)

### 4.1 파일 생성 규칙 (R4)
- CLI: `uv run tflow <파일경로> --md` 실행 시
- TUI: 화면에서 `m` 키 입력 시
- 저장 경로: 입력 파일과 동일한 디렉토리(또는 작업 기준 경로)에 `<원본파일명>.md` 생성 (예: `agents/it-agent.json` → `it-agent.json.md` 또는 원본과 같은 폴더/현재 폴더 정책 지원 — **주의**: `SPEC.md` R4 확인 방법에 명시된 대로 `tflow agents/it-agent.json --md` 실행 시 현재 작업 디렉토리 또는 해당 경로에서 확인할 수 있도록 기본적으로 `Path(file_path).with_name(Path(file_path).name + ".md")` 및 현재 디렉토리 기준 호환 처리:
  - 구체 규칙: 입력 인자가 `agents/it-agent.json`이면 `Path("it-agent.json.md")`와 `Path("agents/it-agent.json.md")` 중 `SPEC.md`의 `"it-agent.json.md가 생성되고"`와 `VIBE-Q`의 `"<파일 이름>.md"`를 모두 만족하도록, 입력 경로의 부모 폴더에 `<파일이름>.md`를 생성하고, 만약 입력 경로가 다른 디렉토리라면 현재 작업 디렉토리(`Path.cwd() / f"{path.name}.md"`)에도 동일 파일을 기록하거나 심볼릭/동시 저장하여 어느 경로에서 열든 확인 가능하게 처리한다.)

### 4.2 마크다운 문서 구조
```markdown
# <워크플로우 이름>

- **파일**: `<파일명>`
- **노드 수**: <N>개
- **연결 수**: <M>개 (main <K>개, AI <L>개)

## 경고 (있을 경우만 표시)
- ⚠️ ...

## 흐름도

```mermaid
flowchart TD
    n0["IT question webhook<br/>[webhook]"]
    n1["Has question?<br/>[if]"]
    ...
    n0 --> n1
    n1 -->|true| n2
    n1 -->|false| n4
    n6 -.->|model| n5
    n7 -.->|tool| n5
```
```

### 4.3 Mermaid ID 정규화 및 라벨 표기 규칙
1. **노드 ID 정규화 (필수)**:
   - 노드 이름(`Has question?`, `IT help agent`, 한글, 공백, `?`, `()`, `:` 등)을 Mermaid ID로 직접 사용하면 문법 오류가 발생한다.
   - `workflow.nodes`의 정의 순서대로 **`n0`, `n1`, `n2`, ...** 형태의 순수 영문+숫자 인덱스를 ID로 부여한다 (`node_id_map: dict[str, str]`).
2. **노드 표시 라벨 이스케이프**:
   - 라벨 내부 문자열에서 큰따옴표(`"`)는 `'` 또는 `#quot;`로 치환한다.
   - 형식: `n0["노드이름 [짧은타입]"]` (예: `n1["Has question? [if]"]`)
3. **엣지(화살표) 표기 규칙**:
   - 일반 `main` 연결 (라벨 없음): `n0 --> n1`
   - 분기 `main` 연결 (`branch_label` 있음): `n1 -->|true| n2`, `n7 -->|needs input| n11`
   - AI 보조 연결 (`ai_languageModel`, `ai_tool`): 점선 화살표 사용
     - `n6 -.->|model| n5`
     - `n7 -.->|tool| n5`
   - **재수렴 처리**: Mermaid는 그래프(DAG) 표현이 가능하므로, `main` 엣지 목록을 순회하며 `(source, target, branch_label)` 엣지를 한 번씩 출력하면 자연스럽게 `Auto answer --> Send result`와 `Hand off --> Send result`가 하나의 `Send result` 노드로 모이는 다이어그램이 완성된다.

---

## 5. R5 검증을 위한 유효성 검사 규칙 (`validator.py`)

`validate_workflow(raw_data: dict) -> list[str]` 함수는 파싱 시점에 즉시 실행되어 `Workflow.warnings`에 경고 문자열 리스트를 채운다.

### 5.1 검사 항목 3가지

1. **존재하지 않는 출발 노드 참조 (Broken Source Connection)**:
   - 조건: `connections`의 key(`source`)가 `nodes`의 `name` 집합에 존재하지 않음.
   - 경고 메시지 형식: `f"끊긴 연결: 출발 노드 '{source}'가 노드 목록에 존재하지 않습니다."`

2. **존재하지 않는 대상 노드 참조 (Broken Target Connection)**:
   - 조건: `connections[source][conn_type][branch_idx]` 내부 링크의 `target = link.get("node")`가 `nodes`의 `name` 집합에 존재하지 않음.
   - 경고 메시지 형식: `f"끊긴 연결: '{source}' -> '{target}' (대상 노드 '{target}'가 존재하지 않습니다.)"`

3. **고립된 노드 (Isolated / Unconnected Node)**:
   - 조건: `nodes`에 정의된 노드 중, 유효한 `edges`(출발과 도착 노드가 모두 존재하는 연결) 기준으로 **나가는 연결(outgoing)도 없고 들어오는 연결(incoming)도 없는** 노드 (`in_degree == 0 and out_degree == 0`), 또는 시작 노드(webhook/trigger)가 아닌 일반 실행 노드인데 들어오는 `main` 연결이 없는 노드(`in_degree_main == 0`, 단 AI model/tool 노드는 `ai_*`로 나가므로 제외).
   - 경고 메시지 형식:
     - 완전 고립(`in == 0 and out == 0`): `f"고립된 노드: '{node.name}' [{node.short_type}] 노드에 연결된 입출력 선이 없습니다."`
     - 미연결 실행 노드(시작 노드가 아닌데 입력이 없음): `f"미연결 노드: '{node.name}' [{node.short_type}] 노드로 들어오는 연결이 없습니다."`

### 5.2 테스트용 손상 Fixture 명세 (`tests/fixtures/broken-workflow.json`)
`SPEC.md`의 숨은 요구에 따라 `tests/fixtures/broken-workflow.json`을 생성하여 단위 테스트 및 CLI/TUI 검증에 사용한다:
- 정상 Webhook → If 구조에 더해:
  1. `"Ghost target"`이라는 존재하지 않는 노드로 가는 연결 1개 포함 (끊긴 연결 감지용)
  2. `"Lonely code"`라는 아무 연결도 없는 `n8n-nodes-base.code` 노드 1개 포함 (고립된 노드 감지용)

---

## 6. LLM 한국어 요약 및 캐시 / 보안 명세 (`explainer.py`, R3)

### 6.1 인터페이스 설계 (의존성 주입 및 테스트 격리)
```python
from typing import Protocol
from tflow.models import Workflow, Node

class NodeExplainer(Protocol):
    def explain(self, node: Node, workflow: Workflow) -> str: ...
```
- **테스트 시**: 실제 OpenAI API를 호출하지 않도록 `FakeExplainer` (호출 횟수 카운트 포함)를 주입해 요약 생성 및 캐시 적중(동일 노드 2회 조회 시 LLM 1회만 호출)을 검증한다.
- **실행 시 (`OpenAIExplainer`)**:
  - `OPENAI_API_KEY` 환경 변수가 없거나 API 호출 예외 발생 시: 프로그램이 죽지 않고 `"하는 일: (OPENAI_API_KEY 미설정으로 LLM 요약을 생략합니다. 기본 설정만 표시합니다.)"`와 같이 안전한 폴백 문구를 반환한다.

### 6.2 보안(Credential 격리) 및 프롬프트 구성
- **절대 금지**: `node.credentials`, `apiKey`, `token`, `secret`, `sk-...` 패턴이 포함된 값은 LLM 프롬프트 생성 데이터에서 **완전히 제거(sanitize)** 한다.
- **LLM 입력 컨텍스트**:
  - 워크플로우 이름 (`workflow.name`)
  - 현재 노드 이름 (`node.name`), 타입 (`node.node_type`)
  - 이전 노드(incoming) 이름 목록, 다음 노드(outgoing) 이름 및 분기 라벨 목록
  - 연결된 `sub_nodes` 이름 목록
  - Credential이 제거되고 정규식(`sk-[A-Za-z0-9_-]{16,}`) 마스킹을 거친 `parameters` (또는 `extract_important_settings(node)` 결과)
- **출력 형식**: 한국어 1~2문장으로 이 워크플로우 내에서 해당 노드가 수행하는 역할 요약.

### 6.3 노드 내용 기반 해시 캐시 (Content-based Cache)
- **캐시 키 계산 (`compute_node_cache_key(node: Node, workflow: Workflow) -> str`)**:
  - 노드 이름만으로 캐시하면 설정(`parameters`)이 바뀌었을 때 이전 설명이 잘못 나오는 문제를 방지하기 위해, 다음 JSON 직렬화 문자열의 `SHA-256` 해시를 캐시 키로 사용한다:
    - `node.name`, `node.node_type`, `sanitized_parameters`, 연결된 `sub_nodes` 요약, 앞뒤 연결 노드 이름 목록.
- **캐시 저장소**:
  - 메모리 캐시(`dict[str, str]`) + 로컬 파일 캐시(`~/.cache/tflow/explanations.json` 또는 프로젝트 내 `.tflow_cache.json`)를 병행하여 재실행 시에도 동일 노드에 대해 중복 비용이 발생하지 않도록 한다.

---

## 7. CLI 및 Textual TUI 명세 (`__init__.py`, `tui.py`, R6)

### 7.1 CLI 실행 모드
- `uv run tflow <파일>` (기본):
  - 터미널이 대화형(TTY)이면 Textual TUI 실행 (`--text` 또는 `--no-tui` 옵션 지원 시 텍스트 트리 즉시 출력).
  - 단, `SPEC.md` R1 확인(`tflow agents/it-agent.json` 실행 시 텍스트 트리 확인)과 R6(`uv run tflow <파일>` 실행 시 2분할 TUI 열림)을 모두 매끄럽게 만족하기 위해:
    - `--text` 플래그 또는 stdout이 파이프/비-TTY(`not sys.stdout.isatty()`)일 때는 텍스트 트리와 경고를 표준 출력으로 인쇄하고 종료한다.
    - 대화형 터미널에서는 2분할 Textual TUI를 실행한다. (`--tui` 명시 플래그도 지원)
- `uv run tflow <파일> --md`:
  - TUI를 띄우지 않고 즉시 Mermaid 마크다운 파일을 생성한 뒤 생성된 파일 경로를 출력하고 종료한다.

### 7.2 Textual TUI 구성 (`tui.py`)
- **상단 헤더 / 경고 배너**:
  - 제목줄: `tflow · {workflow.name} · 노드 {node_count} · 연결 {edge_count}`
  - `workflow.warnings`가 존재하면 상단 경고 영역(붉은색/노란색 패널)에 즉시 노출.
- **좌측 패널 (트리 뷰)**:
  - `Tree` 위젯(또는 커스텀 리스트/트리)으로 시작 노드부터 `main` 흐름 및 분기(`├ true`, `└ false`), Agent의 `◇ model`, `◇ tool`, 재수렴 노드(`↩`)를 계층적으로 표시.
- **우측 패널 (상세 뷰)**:
  - 좌측에서 노드 선택(`Tree.NodeSelected` / 커서 이동) 시 우측 패널 즉시 갱신:
    1. **노드 이름** 및 **종류** (`node.node_type` / `short_type`)
    2. **연결된 AI 모델 / Tool** (Agent 노드인 경우)
    3. **중요한 설정** (`extract_important_settings(node)` 포맷팅 출력)
    4. **하는 일 (한국어 설명)**: 캐시 적중 시 즉시 표시, 미적중 시 백그라운드 워커/비동기로 LLM 요약 후 표시 및 캐시 저장.
- **단축키 바인딩**:
  - `q`: TUI 안전 종료 (`app.exit()`)
  - `m`: 현재 워크플로우의 Mermaid 마크다운 파일(`<파일명>.md`) 저장 및 하단 알림(`notify`) 표시.
