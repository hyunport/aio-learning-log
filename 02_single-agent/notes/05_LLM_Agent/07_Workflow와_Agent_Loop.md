# Workflow·Rule-based Agent·LLM Agent·LangGraph

## Workflow와 Agent의 동작 구조

### 1. Workflow란 무엇인가?

Workflow는 입력을 처리하기 위한 **단계, 순서, 분기와 통제 지점을 개발자가 미리 설계한 실행 구조**입니다.

#### Fixed Workflow

```text
입력 → 날씨 조회 → 야외 장소 검색 → 결과
```

실행 경로가 항상 같습니다. 비가 와도 다음 단계가 야외 장소 검색으로 고정되어 있다면 Tool Result가 경로를 바꾸지 않습니다.

#### Conditional Workflow

```text
날씨 조회
  ├─ 비      → 실내 장소 검색
  ├─ 비 아님 → 야외 장소 검색
  └─ 실패    → 중단
```

결과에 따라 경로가 달라지지만 분기 규칙은 개발자가 작성합니다. Python `if` 문이 미리 정한 경로 중 하나를 선택한다면 Conditional Workflow입니다.

| 기준 | Fixed Workflow | Conditional Workflow |
| --- | --- | --- |
| 실행 순서 | 항상 동일 | 결과에 따라 분기 |
| 판단 주체 | 개발자 | 개발자 규칙 |
| 자율적 계획 | 없음 | 없음 |
| 예측 가능성 | 매우 높음 | 높음 |

### 2. Agent와 AI Agent란 무엇인가?

Agent는 **목표와 현재 상태를 보고 다음 행동을 선택하고, 실행 결과를 관찰하면서 목표 달성을 시도하는 실행 주체**입니다.

```text
목표 확인 → 판단(Reason) → 실행(Act) → 관찰(Observe) → 재판단 또는 종료
```

Agent의 핵심 구성은 다음과 같습니다.

- 달성하려는 Goal
- 진행 상황을 담은 State
- 선택 가능한 Action 또는 Tool
- Result를 관찰하고 State에 반영하는 과정
- 완료·실패·최대 단계 같은 종료 조건

#### Rule-based Agent

개발자가 작성한 규칙이 다음 행동을 판단합니다.

```python
if weather is None:
    action = "get_weather"
elif weather["condition"] == "비":
    action = "search_indoor_places"
else:
    action = "finish"
```

판단·실행·관찰을 반복하므로 Agent 구조이지만 AI Model을 사용하지 않으므로 엄밀하게는 AI Agent가 아닙니다. Mock Agent 또는 Rule-based Agent라고 부릅니다.

#### LLM 기반 AI Agent

LLM이 사용자 목표, 지침, State와 Tool Schema를 보고 다음 행동을 판단합니다.

```text
사용자 목표 + Instructions + Tool Schema
  ↓
LLM
  ├─ Tool Call 선택
  └─ 최종 답변 선택
```

LLM은 판단 주체이고 Python Backend는 모델이 요청한 Tool을 검증하고 실행합니다.

### 3. Workflow, Rule-based Agent와 LLM 기반 AI Agent는 어떻게 다른가?

가장 중요한 기준은 **다음 행동의 판단 주체와 실행 경로가 언제 결정되는가**입니다.

| 기준 | Workflow | Rule-based Agent | LLM 기반 AI Agent |
| --- | --- | --- | --- |
| 다음 행동 판단 | 개발자가 설계한 경로 | 개발자의 규칙 | LLM |
| 실행 경로 | 실행 전에 대부분 결정 | State에 따라 규칙으로 선택 | 실행 중 Model이 동적으로 선택 |
| 반복 | 필요할 때 코드로 구현 | 판단·실행·관찰 반복 | Model·Tool·Result 반복 |
| 새로운 표현 대응 | 제한적 | 작성한 규칙 범위 | 자연어와 Context로 유연하게 대응 |
| 예측 가능성 | 높음 | 비교적 높음 | 상대적으로 낮음 |
| 비용과 지연 | 낮음 | 낮음 | Model 호출만큼 증가 |
| 적합한 문제 | 순서가 명확한 업무 | 규칙을 열거할 수 있는 판단 | 규칙으로 모두 작성하기 어려운 판단 |

Tool 사용 여부만으로는 구분할 수 없습니다. Workflow, Rule-based Agent와 AI Agent 모두 Tool을 사용할 수 있습니다.

Tool 선택 관찰 예제는 LLM이 Tool과 arguments를 선택하는 것까지만 관찰합니다. Tool 실행과 재판단이 없으므로 아직 완성된 Agent Loop는 아닙니다.

전체 Loop 예제는 공용 Backend 함수들을 조합하여 전체 AI Agent Loop를 완성합니다.

```text
LLM 판단 → Tool Call → Backend 검증·실행 → Tool Result 전달
    ↑                                              ↓
    └──────── 추가 Tool Call 또는 최종 답변 ──────┘
```

### 4. Workflow 안에 AI Agent는 어떻게 들어가는가?

실무에서는 전체 시스템을 Agent에게 맡기기보다 **판단이 필요한 구간에 AI Agent를 넣고 결정적인 업무와 안전 통제는 Workflow와 Backend가 담당**하게 합니다.

```text
결정적 Workflow
├─ 입력 검증과 권한 확인
├─ AI Agent가 다음 행동 판단
│    ├─ Tool 제안
│    ├─ Result 관찰
│    └─ 추가 행동 또는 종료 선택
├─ Backend가 Tool Call 검증·실행
├─ 필요하면 사용자 승인
└─ 저장, 감사 로그와 응답 반환
```

| 구성요소 | 책임 |
| --- | --- |
| Workflow | 전체 단계, 통제 지점과 업무 순서 관리 |
| AI Agent | 모호한 요청 해석과 다음 행동 판단 |
| LLM | Tool Call 또는 답변 생성 |
| Backend | 권한·인자 검증과 실제 Tool 실행 |
| Tool | 조회, 검색, 저장 같은 한 가지 기능 수행 |
| Human approval | 결제·삭제·전송 같은 위험 행동 승인 |

Agent의 판단은 시스템 정책보다 우선하지 않습니다. Model이 Tool을 요청해도 Backend Allowlist, arguments 검증과 사용자 권한을 통과해야 실행됩니다.

### 5. LangGraph는 Workflow와 Agent를 어떻게 표현하는가?

LangGraph는 LLM이나 AI Agent 자체가 아닙니다. **Workflow와 Agent Loop의 State, 단계, 이동 경로, 반복과 종료를 Graph로 표현하는 저수준 Orchestration Framework**입니다.

```text
초기 LLM Application: Prompt → Model → Answer
Tool-using AI Agent:  Model → Tool → Result → Model → Tool 또는 Answer
```

Agent가 실제 업무를 수행하면서 상태 저장, 실패 후 재개, 사람 승인, 장시간 실행과 추적이 중요해졌습니다. LangGraph는 State Graph를 기반으로 이러한 실행을 관리하는 방향으로 발전했습니다.

| LangGraph 요소 | 의미 |
| --- | --- |
| State | Node 사이에서 공유하고 갱신하는 실행 정보 |
| Node | Model 호출, Tool 실행, 검증 같은 한 단계 |
| Edge | 다음 Node로 이동하는 경로 |
| Conditional Edge | State나 판단 결과에 따라 경로 선택 |
| Loop | Tool Result 이후 Agent Node로 돌아가 재판단 |
| `START` / `END` | Graph 시작과 종료 |

#### Workflow를 Graph로 표현

```text
START → validate → search → answer → END
```

개발자가 다음 Node를 정하면 LangGraph로 작성했더라도 Workflow입니다.

#### AI Agent를 Graph로 표현

```text
START → OpenAI Agent Node
                   ↓
             Tool Call이 있는가?
              ├─ 있음 → Backend Tool Node → Agent Node
              └─ 없음 → 최종 답변 → END
```

Agent Node 안의 LLM이 Tool과 종료를 판단합니다. Tool Node는 판단 주체가 아니라 선택된 Tool을 검증하고 실행합니다.

| Agent 개념 | 순수 Python | LangGraph |
| --- | --- | --- |
| 실행 정보 | `state` 딕셔너리 | Graph State |
| Model 판단 | Responses API 호출 | Agent Node |
| Tool 실행 | Loop 내부 함수 호출 | Backend Tool Node |
| Result 전달 | `function_call_output` | State 갱신 |
| 반복 | `for`·`while` | Agent Node로 돌아가는 Edge |
| 종료 | `if`와 `return` | Conditional Edge → `END` |

```text
LangGraph를 사용했다 = AI Agent다       X
Node가 여러 개다 = Multi-Agent다        X
LLM이 목표와 State로 행동을 판단한다    → AI Agent
```

### 6. 이 과정에서 LangGraph를 어떻게 다루는가?

이 과정의 중심은 LangGraph 사용법이 아니라 **AI Agent와 Multi AI Agent Orchestration의 동작 원리**입니다. Agent의 Goal, State, Tool, Result, 반복과 종료를 먼저 순수 Python으로 구현하여 Framework 없이도 구조를 설명하고 수정할 수 있게 합니다.

```text
이 과정의 필수 학습
├─ LLM이 다음 행동을 판단하는 AI Agent
├─ Tool 실행과 Result 기반 재판단
├─ Agent의 State, 반복과 종료 조건
└─ 여러 Agent의 역할, 위임, Handoff, 실패 처리와 결과 통합

선택 비교 학습
└─ 같은 Agent Loop를 LangGraph의 State, Node와 Edge로 표현
```

Multi AI Agent Orchestration도 LangGraph 없이 구현할 수 있습니다. Python 함수, 상태 객체, Queue와 Backend Service만으로도 Agent 선택, 병렬 실행, Handoff와 결과 통합을 구성할 수 있습니다. 중요한 것은 특정 Framework가 아니라 다음 책임을 명확히 설계하는 것입니다.

- 어떤 Agent가 어떤 Goal과 역할을 가지는가?
- Supervisor 또는 Orchestrator가 누구에게 작업을 위임하는가?
- Agent 사이에 어떤 Context만 전달하는가?
- Tool 권한과 사용자 데이터는 어떻게 격리하는가?
- 일부 Agent가 실패하면 재시도, 대체 또는 중단 중 무엇을 선택하는가?
- 누가 전체 작업의 완료를 판단하고 결과를 통합하는가?

LangGraph는 이 구조를 State Graph로 표현하고 싶을 때 사용할 수 있는 **선택 도구**입니다. 복잡한 분기, Checkpoint, 중단 후 재개 같은 요구가 생기면 도움이 될 수 있지만, LangGraph를 사용해야만 AI Agent나 Multi AI Agent가 되는 것은 아닙니다.

### 핵심 정리

```text
Workflow
= 개발자가 실행 경로와 통제 지점을 설계한다.

Rule-based Agent
= 개발자 규칙이 State를 보고 다음 행동을 반복 선택한다.

LLM 기반 AI Agent
= LLM이 목표, State와 Tool Result로 다음 행동이나 종료를 판단한다.

LangGraph
= Workflow와 Agent Loop를 State Graph로 표현하고 운영하는 선택 Framework다.

Multi AI Agent Orchestration
= 서로 다른 목표·역할·전문 Context를 가진 여러 AI Agent의 선택, 위임, Handoff,
  실행 순서, 권한, 실패 처리, 결과 통합과 전체 종료를 연결하고 통제한다.
```

파일 순서를 외우기보다 **판단 주체가 개발자, 규칙 또는 LLM 중 누구인지 구분하는 것**이 이 장의 학습 목표입니다.

## Agent 동작 점검

### 1. 판단 주체

- [ ] LLM이 사용자 Goal과 현재 State를 읽는가?
- [ ] LLM이 Tool 호출, 사용자 질문 또는 종료 중 다음 행동을 선택하는가?
- [ ] 단순히 LLM을 한 번 호출한 프로그램을 Agent라고 부르고 있지는 않은가?
- [ ] 고정된 `if/else` 정책이라면 Rule-based Agent 또는 Workflow로 정확히 구분했는가?

### 2. Tool 실행 경계

- [ ] Model에는 허용된 Tool Schema만 제공하는가?
- [ ] Model의 Tool Call을 실행 명령이 아닌 제안으로 취급하는가?
- [ ] Backend가 Tool Allowlist와 arguments를 검증하는가?
- [ ] 사용자 ID, 소유권과 권한을 Backend가 다시 검사하는가?
- [ ] 외부 상태를 변경하는 Tool에는 필요한 승인 절차가 있는가?

### 3. Agent Loop와 State

- [ ] Tool Result를 Model에 다시 전달하는가?
- [ ] Result가 다음 Tool, 재시도, 질문 또는 종료 판단에 사용되는가?
- [ ] Goal, 현재 단계, Tool Result와 실행 횟수를 구분해서 저장하는가?
- [ ] 대화 History, 업무 State, 장기 Memory와 Trace를 같은 개념으로 취급하지 않는가?

### 4. 종료와 실패

- [ ] 성공 종료 조건이 명확한가?
- [ ] Tool이 필요 없는 요청도 바로 종료할 수 있는가?
- [ ] 최대 반복 횟수가 있는가?
- [ ] `model_error`, `invalid_tool_call`, `tool_error`를 구분하는가?
- [ ] 권한 거부와 사용자 승인 대기를 무의미하게 재시도하지 않는가?
- [ ] 모든 실행에 구조화된 `termination_reason`이 남는가?

### 5. 관찰과 평가

- [ ] LLM 호출과 Tool 호출을 Trace에서 확인할 수 있는가?
- [ ] Tool 이름, 검증된 arguments와 Result를 추적할 수 있는가?
- [ ] Tool Result에 없는 사실을 최종 답변이 만들어내지 않는지 평가하는가?
- [ ] 정상, 빈 결과, 잘못된 입력, Tool 실패와 반복 초과를 시험하는가?
- [ ] 호출 횟수, 토큰 비용과 응답 지연을 측정하는가?

### 6. Workflow와 Multi-Agent 선택

- [ ] 순서가 명확한 부분은 Workflow로 유지했는가?
- [ ] 불확실한 판단이 필요한 부분에만 Agent를 사용했는가?
- [ ] Tool이나 Node가 많다는 이유만으로 Multi-Agent로 나누지 않았는가?
- [ ] 독립 Goal, 전문 Context, Tool 권한 또는 평가 기준이 있을 때만 Agent 분리를 검토했는가?
- [ ] 여러 Agent가 필요하다면 공유 State, Handoff, 실패와 전체 종료의 책임자를 정했는가?

### 최종 판단

```text
Model이 답변만 생성한다
→ LLM Application

Model이 고정 Workflow의 한 단계를 수행한다
→ LLM-enhanced Workflow

규칙이 관찰 결과를 보고 행동을 반복 선택한다
→ Rule-based Agent Loop

LLM이 Goal과 Tool Result를 보고 다음 행동과 종료를 반복 선택한다
→ LLM-based AI Agent

Workflow, Agent, Memory, 승인과 평가가 하나의 시스템으로 연결된다
→ Agentic System
```

체크되지 않은 항목이 있다고 무조건 잘못된 시스템은 아닙니다. 다만 빠진 항목이 의도적인 단순화인지, 운영 전에 보강해야 할 위험인지 설명할 수 있어야 합니다.
