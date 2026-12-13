# Multi-Agent Orchestration 패턴과 선택 기준

## 오케스트레이션 패턴

### 10. Multi-Agent 오케스트레이션 패턴

여러 Agent를 연결할 때는 Agent끼리 자유롭게 대화하게 하기보다 입력, 출력, 반복 횟수와 종료 조건을 통제하는 것이 좋습니다.

#### Coordinator 패턴

```text
사용자
   ↓
Coordinator Agent
   ├─ Research Agent
   ├─ Analysis Agent
   └─ Writing Agent
```

Coordinator가 요청을 분해하고 적절한 Agent에게 작업을 배정한 뒤 결과를 종합합니다. 일반적으로 가장 이해하기 쉬운 Multi-Agent 구조입니다.

- Coordinator가 각 Agent의 입력을 명확히 만들어야 합니다.
- Worker 결과는 자연어만이 아니라 구조화된 Schema로 받는 것이 좋습니다.
- 어떤 Worker가 실패했는지 Trace에 남겨야 합니다.

#### 고정 Pipeline 패턴

```text
Research Agent → Draft Agent → Review Agent → 최종 결과
```

순서가 명확한 문서 작성, 코드 생성과 검토 업무에 적합합니다. 여러 Agent가 있지만 Workflow가 실행 순서를 통제하므로 `Multi-Agent Workflow`라고 볼 수 있습니다.

#### Supervisor 반복 패턴

```text
Worker Agent
    ↓
Supervisor Agent
    ├─ 통과 → 종료
    └─ 수정 요청 → Worker Agent
```

검토 기준을 만족할 때까지 제한된 횟수로 반복합니다. 최대 수정 횟수, 명시적인 통과 기준, 실패 종료 이유와 같은 피드백의 무한 반복 방지가 필요합니다.

#### 병렬 Worker 패턴

```text
             ┌→ Worker A ─┐
Coordinator ─┼→ Worker B ─┼→ 결과 종합
             └→ Worker C ─┘
```

독립적인 조사와 분석에 적합합니다. 결과 종합 단계에서는 중복, 상충되는 주장과 출처를 처리해야 합니다.

#### Handoff 패턴

```text
상담 Agent → 기술 문제 발견 → 기술 지원 Agent로 인계
```

현재 Agent가 더 적합한 역할에 대화와 필요한 State를 넘깁니다. 전체 내부 Context를 그대로 넘기기보다 업무에 필요한 최소 정보만 전달해야 합니다.

## 여러 패턴의 지도와 적용 기준

### 이번 단원에서 미리 보는 Pattern

| Pattern | 핵심 질문 | 최소 구조 | 사용하지 않아도 되는 경우 | 구체적인 예 |
| --- | --- | --- | --- | --- |
| Independent Agents | Agent가 여러 개면 협업인가? | A, B, C를 각각 실행 | 하나의 결과만 필요할 때 | Weather·Place·Budget Agent가 각각 조사 결과만 출력하고 전체 여행 계획은 만들지 않음 |
| Sequential | 앞 결과가 다음 입력인가? | A → B → C | 작업이 서로 독립적일 때 | Research Agent의 자료를 Writer Agent가 글로 작성하고 Reviewer Agent가 검토함 |
| Parallel + Join | 독립 결과를 모두 합쳐야 하는가? | A·B·C → Join | 일부 결과만 선택하면 될 때 | Weather·Place·Budget Agent가 독립적으로 조사하고 Itinerary Agent가 하나의 여행 일정으로 합침 |
| Router | 요청마다 담당 하나가 다른가? | Router → A 또는 B | 항상 같은 Agent를 실행할 때 | 고객 질문을 분류하여 배송·환불·기술지원 Agent 중 하나만 선택함 |
| Supervisor–Worker | 중간 결과로 다음 역할이 바뀌는가? | Supervisor ↔ Workers | 경로가 고정되어 있을 때 | 코드 분석 결과에 따라 Developer Agent를 호출하고, 수정 후 Reviewer Agent를 추가 호출함 |
| Handoff | 업무 책임 자체가 이동하는가? | A → 책임·Context → B | 결과만 잠깐 요청할 때 | Support Agent가 주문번호와 상담 이유를 전달하며 환불 업무 책임을 Refund Agent에게 넘김 |
| Evaluator–Reviser | 생성과 검증을 반복해야 하는가? | 작성 → 평가 → 수정 | 결정적 규칙으로 한 번 검사 가능할 때 | Writer Agent의 안내문을 Evaluator Agent가 평가하고 실패하면 Reviser Agent가 최대 5회 수정함 |
| Provider Failover | 같은 계약으로 Provider를 바꿀 수 있는가? | Primary 실패 → Secondary | 실패 시 즉시 중단해야 할 때 | Gemma가 Timeout 또는 오류를 반환하면 실패 기록을 남기고 같은 요청을 GPT로 다시 실행함 |

하나의 서비스는 Pattern 하나만 사용하는 것이 아닙니다. 예를 들어 Router가 요청 종류를
선택하고, 선택된 여행 Workflow 안에서는 Weather·Place Agent를 Parallel로 실행한 뒤 Join할
수 있습니다. 중요한 것은 복잡한 Pattern을 많이 쓰는 것이 아니라 각 구간의 의존성과 책임에
맞는 가장 단순한 Pattern을 선택하는 것입니다.

### Pattern을 잘못 선택한 신호

- Agent마다 Prompt 이름만 다르고 Goal·Context·Tool이 사실상 같습니다.
- 모든 Agent가 전체 대화와 모든 Tool을 공유합니다.
- Router가 업무까지 수행하여 Worker와 책임이 겹칩니다.
- Parallel이라고 설명하지만 앞 Agent의 결과를 다음 Agent가 필요로 합니다.
- Join 없이 Agent 결과 목록을 그대로 사용자에게 전달합니다.
- Supervisor가 최대 단계 없이 Worker를 계속 호출합니다.
- Handoff 대상과 전달 Context가 문자열 설명에만 있고 계약이 없습니다.
- Evaluator가 통과 기준 없이 취향에 따라 반복합니다.
- Failover가 첫 오류를 숨겨 정상 Provider처럼 표시합니다.

#### 여기서 계약(Contract)이란 무엇인가

이 과정에서 말하는 계약은 법률 계약서가 아니라, **Agent와 Agent 또는 Agent와 Tool 사이에서
무엇을 입력받고 무엇을 반환하며 어떤 조건을 지켜야 하는지 정한 명시적인 규칙**입니다.

```text
보내는 Agent
→ 정해진 입력 형식
→ 받는 Agent
→ 정해진 출력 형식
→ Orchestrator가 검증
```

예를 들어 Support Agent가 Refund Agent에게 업무를 넘긴다면 “환불을 처리해 주세요”라는
문장만 전달하는 것으로는 부족합니다. 최소한 다음 내용이 정해져 있어야 합니다.

| 계약 항목 | 확인할 질문 | 환불 Handoff 예 |
| --- | --- | --- |
| 입력 | 받는 Agent에게 반드시 필요한 값은 무엇인가? | `order_id`, `reason`, `requested_amount` |
| 출력 | 성공과 실패를 어떤 형태로 반환하는가? | `status`, `refund_id`, `error` |
| 자료형 | 문자열·숫자·목록 중 어떤 형식인가? | 금액은 0 이상의 숫자 |
| 필수 여부 | 누락되면 실행을 중단할 값은 무엇인가? | `order_id`는 필수 |
| 허용 값 | 선택 가능한 값의 범위는 무엇인가? | `status`: proposed·approved·rejected |
| 권한 | 어떤 Tool을 실행할 수 있는가? | 정책 조회는 가능, 실제 환불은 승인 후 가능 |
| 책임 | Handoff 후 현재 담당자는 누구인가? | Refund Agent가 환불 검토 책임을 가짐 |
| 종료 조건 | 언제 성공·실패·재시도로 끝나는가? | 정책 검증 실패 시 rejected로 종료 |

#### Prompt와 계약의 차이

Prompt는 AI Agent에게 기대하는 행동을 자연어로 설명합니다. 계약은 실제 실행 경계에서
입력과 출력이 규칙을 지키는지 검사합니다.

```text
Prompt
"주문번호와 환불 사유를 확인하고 안전하게 처리하세요."

계약
order_id: 비어 있지 않은 문자열
reason: 필수 문자열
requested_amount: 0 이상의 숫자
status: proposed | approved | rejected 중 하나
```

Prompt만 있으면 AI Agent가 필드를 빠뜨리거나 이름을 다르게 만들 수 있습니다. 계약이 있으면
Orchestrator가 다음 Agent를 실행하기 전에 누락·형식·허용 값 오류를 발견하고 중단할 수
있습니다.

#### 문자열 약속과 실행 가능한 계약

다음은 사람이 읽을 수는 있지만 프로그램이 검증하기 어려운 문자열 약속입니다.

```python
handoff_message = "Refund Agent에게 주문번호와 환불 사유를 전달한다."
```

다음처럼 구조화된 Model을 사용하면 필수 값과 허용 범위를 실행 시점에 검사할 수 있습니다.

```python
from typing import Literal

from pydantic import BaseModel, Field


class RefundHandoff(BaseModel):
    from_agent: Literal["support_agent"]
    to_agent: Literal["refund_agent"]
    order_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    requested_amount: int = Field(ge=0)
```

이 Model에서 `order_id`가 없거나 `requested_amount`가 음수이면 Handoff를 실행하지 않습니다.
즉, 계약은 문서에만 적어 두는 설명이 아니라 Python과 Pydantic이 확인할 수 있는 실행 규칙이
되어야 합니다.

#### Multi-Agent에서 계약이 중요한 이유

Single Agent 안에서는 이전 단계의 결과를 같은 Prompt Context에서 계속 사용할 수 있습니다.
Multi-Agent에서는 결과가 다른 Agent, 다른 Process 또는 다른 Server로 이동하므로 경계마다
정보가 누락되거나 잘못 해석될 가능성이 커집니다.

- Sequential에서는 앞 Agent의 출력이 다음 Agent의 필수 입력 계약이 됩니다.
- Parallel + Join에서는 Join에 필요한 결과가 모두 도착했는지 계약으로 확인합니다.
- Router에서는 선택 결과가 허용된 Worker ID인지 검사합니다.
- Supervisor에서는 다음 Worker와 최대 단계가 계약 범위 안인지 확인합니다.
- Handoff에서는 대상, 이전할 책임, 최소 Context를 계약으로 남깁니다.
- Evaluator에서는 점수, 통과 여부, 수정 Feedback의 형식을 고정합니다.
- Failover에서는 Primary와 Secondary가 같은 출력 계약을 반환해야 합니다.

좋은 계약은 Agent가 자유롭게 생성할 수 있는 내용과 Python이 반드시 통제할 규칙을 분리합니다.
자연어 답변 내용은 AI Agent가 만들 수 있지만, 권한·금액 범위·허용 대상·반복 횟수·종료 상태는
코드가 검증해야 합니다. 이 개념은 다음 단원 Agent 역할과 계약 단원에서 Pydantic 입력·출력
Model로 더 자세히 실습합니다.

### 다른 업무에도 적용하기

여행은 전체 과정을 연결하는 주제이고, `03`과 `05`에서는 같은 기준을 다른 업무에
적용합니다.

| 업무 | 구분할 질문 |
| --- | --- |
| 고객지원과 환불 | 조회 Agent와 실제 환불 Agent의 권한을 분리해야 하는가? |
| 코드 생성과 보안 검토 | 작성자와 검토자의 독립 평가 기준이 필요한가? |
| 콘텐츠 맞춤법 검사 | Agent보다 결정적인 Workflow나 Tool로 충분한가? |
| 장애 분석과 서버 재시작 | 분석 Context와 운영 변경 권한을 격리해야 하는가? |

주제가 달라져도 Agent 수가 아니라 Goal·Context·권한·평가·종료 기준으로 판단합니다.

### Orchestration Pattern 지도

Python Orchestrator가 허용 Agent·필수 결과·최대 반복·종료를
통제하며, LLM은 전문 결과 생성·분류·검토·수정을 담당합니다.

#### 1. Sequential

```text
Research Agent → Writer Agent → Reviewer Agent
```

앞 결과가 다음 단계의 필수 입력일 때 사용합니다. 순서가 명확하지만 앞 단계가 늦거나
실패하면 뒤 단계도 기다리거나 중단됩니다. 이 Sequential 예제에서는 결과 전달과 중간 실패 경계를 확인합니다.

#### 2. Parallel + Join

```text
Weather Agent ─┐
Place Agent   ─┼→ Join → Itinerary Agent
Budget Agent  ─┘
```

서로 의존하지 않는 조사는 병렬로 실행할 수 있습니다. 이 입문 예제는 아직 Thread나
비동기를 사용하지 않고 독립 Agent를 순서대로 호출하여 구조와 Join 경계만 확인합니다.
실제 병렬 처리와 부분 실패는 Orchestration 단원에서 확장합니다.

#### 3. Router

```text
요청 → Router ─┬→ Delivery Agent
               ├→ Refund Agent
               └→ Technical Support Agent
```

요청마다 필요한 역할 하나가 달라질 때 적합합니다. Router는 직접 업무를 수행하지 않고
허용된 Agent를 선택합니다. 한 번 선택하고 끝나는 구조라는 점이 Supervisor와 다릅니다.

#### 4. Supervisor–Worker

```text
Supervisor → Worker 선택 → 결과 확인 → 다음 Worker 또는 종료
```

한 번의 Routing으로 끝나지 않고 중간 결과에 따라 다음 작업을 정할 때 사용합니다.
최대 단계와 완료 조건을 Python이 보장해야 하며 Supervisor에게 무제한 반복 권한을
주지 않습니다. 이 입문 예제의 Supervisor는 Python으로 순서를 통제하고 Worker만 실제
LLM을 사용합니다. 결과를 보고 다음 역할을 동적으로 선택하는 LLM 기반 Supervisor는 Supervisor와 Routing
단원에서 확장합니다.

#### 5. Handoff

```text
Support Agent ── 책임과 최소 Context ──→ Refund Agent
```

단순 계산을 요청하고 결과를 돌려받는 호출과 달리 현재 업무의 책임 주체가 바뀝니다.
누가 누구에게 어떤 책임을 넘겼는지가 계약에 남아야 합니다. 상세 Guard는 Handoff와 Context 단원에서
학습합니다.

#### 6. Evaluator–Reviser

```text
Writer → Evaluator ── 통과 → 종료
             └─ 실패 → Reviser → 재평가
```

생성과 평가에 독립 기준이 필요할 때 적합합니다. 평가가 실패할 때 무한 수정하지 않도록
최대 5회 반복과 종료 이유를 기록하며, 기준을 통과하면 즉시 조기 종료합니다.

#### 7. Provider Failover

```text
Gemma Primary ── 실패 → GPT Secondary
```

동일한 출력 계약을 유지한 채 다른 실제 Provider를 시도합니다. 첫 실패를 숨기지 않고
`attempts`에 모델과 오류를 남깁니다. 수업에서는 Gemma가 정상인 경우를 먼저 실행한 뒤,
`GEMMA_MODEL`을 존재하지 않는 이름으로 잠시 바꿔 Failover를 관찰하고 즉시 복원합니다.

### 어떤 Pattern을 선택할까요?

| 상황 | 먼저 검토할 Pattern | 실사용 예 |
| --- | --- | --- |
| 앞 결과가 다음 입력에 반드시 필요 | Sequential | ① Research Agent의 조사 결과로 Writer Agent가 보고서 작성<br>② 요구사항 분석 후 Developer Agent가 코드를 생성하고 Reviewer Agent가 검토 |
| 여러 작업이 독립적이고 결과를 모두 사용 | Parallel + Join | ① 날씨·장소·예산을 동시에 조사한 뒤 여행 일정으로 통합<br>② 여러 문서의 요약을 독립적으로 만든 뒤 하나의 종합 보고서로 통합 |
| 요청마다 담당 Agent 하나가 다름 | Router | ① 고객 문의를 배송·환불·기술지원 Agent 중 하나에게 전달<br>② 질문을 재무·법률·인사 Agent 중 적합한 담당자에게 전달 |
| 중간 결과에 따라 다음 역할이 달라짐 | Supervisor–Worker | ① 장애 분석 결과에 따라 Database·Network·Application Agent 중 다음 담당자를 선택<br>② 코드 분석 결과에 따라 Developer를 호출하거나 바로 Reviewer에게 전달 |
| 업무 책임 자체를 다른 Agent에게 이전 | Handoff | ① 배송 상담 중 환불 요청이 확인되면 Refund Agent에게 주문 Context와 책임 이전<br>② 일반 상담에서 보안 사고가 확인되면 Security Agent에게 사건 처리 책임 이전 |
| 생성 결과를 독립 기준으로 반복 개선 | Evaluator–Reviser | ① Writer의 안내문을 Policy Evaluator가 검사하고 실패 항목을 Reviser가 수정<br>② 생성된 SQL을 Safety Evaluator가 검토하고 위험 Query면 제한 횟수 안에서 다시 작성 |

Pattern 이름부터 선택하지 않습니다. 의존성, 책임, Context, 권한, 실패와 종료 조건을
먼저 그린 뒤 가장 단순한 구조를 선택합니다.

## LangGraph로의 대응

### 구분

```text
retry   같은 Agent와 작업을 제한적으로 다시 실행
replan  Agent·순서·의존성을 다시 결정
fallback 대체 Provider·Tool·결과를 사용
escalation 사람이 판단하도록 전달
```

LangGraph는 Orchestration을 구현하는 도구 중 하나입니다. 먼저 Python 코드로
상태와 종료 조건을 이해한 뒤 Graph로 변환합니다.

### Python Orchestration에서 LangGraph로 이동하기

이 과정에서는 LangGraph를 바로 사용하기 전에 순수 Python 코드로 다음 내용을 먼저
이해합니다.

- 어떤 Agent를 실행할지 결정하는 방법
- Agent 결과를 공통 State에 저장하는 방법
- 조건에 따라 다음 Agent를 선택하는 방법
- 평가 실패 후 Agent를 다시 실행하는 방법
- 최대 반복 횟수와 종료 조건을 적용하는 방법

이 구조를 이해한 후 다음과 같이 Graph 구성 요소로 옮깁니다.

| Python Orchestration | LangGraph |
| --- | --- |
| Agent 실행 함수 | Node |
| 함수 실행 순서 | Edge |
| `if` 조건 분기 | Conditional Edge |
| 공유 실행 데이터 | State |
| 반복문 | 순환 Edge와 종료 조건 |
| 실행 종료 | `END` |

LangGraph가 Workflow를 자동으로 설계하는 것은 아닙니다. Agent 역할, State, 분기 조건,
재시도, 권한과 종료 기준은 개발자가 먼저 설계해야 합니다.
