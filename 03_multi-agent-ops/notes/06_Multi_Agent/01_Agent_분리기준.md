# Single Agent와 Multi-Agent의 분리 기준

## Agent의 경계와 설계 기준

### 1. 가장 먼저 구분할 네 가지

#### Tool

Tool은 판단하는 주체가 아니라 한 가지 작업을 수행하는 기능입니다.

```python
get_weather(city)
search_attractions(city)
add_to_itinerary(place)
```

Tool의 일반적인 특징은 다음과 같습니다.

- 입력과 출력 계약이 명확합니다.
- 한 가지 책임을 수행합니다.
- 사용자 목표를 스스로 만들지 않습니다.
- 다른 Tool을 선택하지 않습니다.
- 실행 결과만 반환합니다.
- Backend가 허용한 범위 안에서만 실행됩니다.

날씨 조회, 문서 검색, SQL 조회, 이메일 초안 저장과 일정 등록 등이 Tool에 해당합니다.

#### Workflow

Workflow는 개발자가 미리 정한 단계와 규칙에 따라 Tool이나 함수를 실행합니다.

```text
입력 검증 → 회원 조회 → 재고 조회 → 예약 가능 여부 검사 → 결과 반환
```

조건 분기가 있어도 다음 경로가 명시적인 코드나 업무 규칙으로 결정된다면 Workflow입니다.

```text
결제 금액이 100만 원 이상인가?
├─ 예     → 관리자 승인
└─ 아니오 → 자동 처리
```

Workflow의 핵심은 **동일한 상태와 입력에는 동일한 경로와 결과가 필요하다**는 것입니다.

#### Single Agent

Single Agent는 하나의 Model 또는 하나의 Agent Loop가 현재 목표와 State를 보고 다음 행동을 결정합니다.

```text
사용자
   ↓
Travel Agent
   ├─ 날씨 Tool
   ├─ 관광지 Tool
   ├─ 호텔 Tool
   ├─ 일정 Tool
   └─ 사용자에게 재질문
```

Tool이 여러 개여도 다음 행동을 결정하는 주체는 `Travel Agent` 하나입니다.

```text
하나의 목표
하나의 주요 판단 Context
하나의 Agent State
하나의 다음 행동 결정 Loop
여러 개의 Tool
```

다음 흐름도 Single Agent 예제입니다.

```text
Tool 1 실행 → Tool 2 실행 → 사용자 질문
→ 기존 State로 재개 → Tool 3 실행 → 종료
```

실행이 여러 단계이고 Tool이 세 개이지만 판단 흐름과 상태를 소유하는 Agent는 하나입니다.

#### Multi-Agent

Multi-Agent는 역할, 목표, 판단 기준, Context 또는 권한이 다른 Agent가 여러 개 존재하는 구조입니다.

```text
사용자 요청
   ↓
Coordinator Agent
   ├─ Weather Agent
   │    └─ 날씨 Tool
   ├─ Travel Research Agent
   │    └─ 관광지·호텔 검색 Tool
   └─ Schedule Agent
        └─ 일정 조회·등록 Tool
```

각 Agent는 단순 함수가 아니라 자신의 판단 과정과 제한된 실행 범위를 가집니다.

```text
Weather Agent
- 날씨 분석 목표와 전용 지침
- 날씨 관련 Context와 Tool
- 분석 완료 조건

Schedule Agent
- 일정 구성 목표와 전용 지침
- 캘린더 Context와 Tool
- 일정 충돌 해결 기준과 완료 조건
```

### 2. 무엇이 Agent의 경계인가

Agent를 나눌 때는 이름이나 파일 경계가 아니라 다음 요소를 확인합니다.

| 경계 | 확인할 질문 |
| --- | --- |
| Goal | 서로 독립적으로 달성하거나 평가할 수 있는 목표인가? |
| Decision | 각 역할이 다음 행동을 별도로 판단하는가? |
| Context | 서로 다른 정보와 대화 기록이 필요한가? |
| Tool | 역할마다 사용하는 Tool 집합이 크게 다른가? |
| Permission | 역할마다 접근 권한을 격리해야 하는가? |
| State | 독립적으로 유지하거나 재개해야 하는 상태가 있는가? |
| Completion | 역할마다 완료 조건과 실패 조건이 다른가? |
| Evaluation | 역할별 품질 기준을 별도로 측정할 수 있는가? |

이 중 여러 경계가 실제로 존재하면 Agent 분리를 고려할 수 있습니다. 반대로 공통 목표와 State에서 고정된 함수만 실행한다면 하나의 Agent 내부 단계나 Tool일 가능성이 큽니다.

### 3. Multi-Agent처럼 보이지만 아닌 구조

#### Node가 여러 개인 Graph

```text
Planner Node → Tool Node → Validation Node → Answer Node
```

LangGraph Node가 여러 개라고 Multi-Agent가 되지는 않습니다. 하나의 공통 목표와 State를 처리하는 단계라면 하나의 Agent Workflow입니다.

#### 역할 이름이 붙은 함수

```text
SearchAgent
ValidationAgent
FormatterAgent
```

이름에 `Agent`가 있어도 정해진 함수만 실행하고 다음 행동을 판단하지 않는다면 실제로는 검색 함수, 검증 함수 또는 포맷 함수입니다.

#### LLM을 호출하는 모든 단계

LLM을 호출한다고 모두 Agent인 것도 아닙니다.

```text
문서 요약 LLM
문의 유형 분류 LLM
arguments 추출 LLM
```

정해진 입력을 한 번 변환하고 종료한다면 `LLM Node`, `Classifier` 또는 `Worker`라고 부르는 편이 정확합니다.

#### Tool을 여러 개 호출하는 Workflow

```text
항상 날씨 조회 → 항상 관광지 검색 → 항상 결과 요약
```

Tool이 세 개 이상이어도 순서가 고정되어 있다면 Agent가 아니라 Tool을 사용하는 Workflow입니다.

### 4. 기본 선택은 Single Agent

처음에는 다음 구조로 시작하는 것이 좋습니다.

```text
하나의 Agent
+ 명확하게 분리된 Tool
+ 결정적인 Backend Workflow
+ 필요한 사용자 승인
```

Single Agent의 장점은 다음과 같습니다.

- 구현과 디버깅이 쉽습니다.
- 전체 Context를 한곳에서 관리할 수 있습니다.
- Model 호출 횟수와 비용이 비교적 적습니다.
- 실행 경로와 실패 원인을 추적하기 쉽습니다.
- Agent 사이의 결과 충돌과 책임 전가가 없습니다.
- 테스트해야 할 Agent 조합이 적습니다.
- 사용자 대화의 일관성을 유지하기 쉽습니다.

다음 조건에서는 Single Agent가 적합합니다.

- 하나의 사용자 목표를 처리합니다.
- 사용하는 Tool들이 서로 밀접하게 연관되어 있습니다.
- 하나의 System Prompt와 Context로 판단할 수 있습니다.
- 작업이 대부분 순차적으로 실행됩니다.
- 역할별 권한 격리가 필요하지 않습니다.
- 하나의 State로 실행을 설명하고 재개할 수 있습니다.
- Agent를 나눠도 독립적인 평가 기준을 만들기 어렵습니다.

예를 들어 일반적인 여행 도우미는 하나의 Agent로 충분합니다.

```text
Travel Agent
├─ 날씨 조회
├─ 관광지 검색
├─ 호텔 검색
├─ 사용자 재질문
└─ 일정 등록
```

Tool이 다섯 개라는 이유만으로 Agent를 다섯 개로 나누지 않습니다.

### 5. Multi-Agent를 고려할 구체적인 근거

Multi-Agent는 더 발전된 구조라서 선택하는 것이 아닙니다. Single Agent에서 측정 가능한 문제가 발생했고, 역할 분리가 그 문제를 해결할 때 선택합니다.

#### 서로 다른 전문 지식과 지침이 필요한 경우

```text
법률 검토 Agent
기술 검토 Agent
재무 검토 Agent
```

각 분야의 판단 기준과 참고 문서가 크게 다르면 하나의 Prompt에 모든 규칙을 넣었을 때 지시가 충돌하거나 중요한 규칙이 희석될 수 있습니다.

분리 근거:

- 사용하는 전문 용어와 문서가 다릅니다.
- 결과를 평가하는 기준이 다릅니다.
- 각 역할이 독립적인 수정 의견을 낼 수 있습니다.

#### Context를 분리해야 하는 경우

```text
고객 상담 Agent
내부 보안 분석 Agent
관리자 운영 Agent
```

모든 Agent가 모든 Context를 볼 필요가 없으며, 오히려 보면 안 되는 경우도 있습니다.

- 개인정보와 내부 운영 정보를 격리해야 합니다.
- 분야별 문서가 너무 커서 하나의 Context에 넣기 어렵습니다.
- Agent별로 필요한 기억과 대화 기록이 다릅니다.

#### Tool과 권한을 역할별로 격리해야 하는 경우

```text
Research Agent
└─ 읽기 전용 검색 Tool

Execution Agent
└─ 등록·변경 Tool

Backend Policy
└─ 실행 권한과 사용자 승인 검증
```

조회 역할과 변경 역할을 분리하면 실수로 상태 변경 Tool을 선택할 가능성을 줄일 수 있습니다. 하지만 보안 승인을 LLM Agent의 판단에만 맡기면 안 됩니다. 최종 권한 검사는 Backend가 수행해야 합니다.

#### 독립적인 작업을 병렬 처리할 수 있는 경우

```text
시장 조사 Agent ─────┐
기술 조사 Agent ─────┼─→ 결과 종합 Agent
경쟁사 조사 Agent ───┘
```

서로 의존하지 않는 조사를 동시에 실행하면 전체 시간을 줄일 수 있습니다.

- 각 작업의 입력과 출력 계약이 명확합니다.
- 한 작업의 중간 결과가 다른 작업에 필요하지 않습니다.
- 각각 실패하거나 재시도해도 다른 작업에 영향을 주지 않습니다.

#### 작성과 검토의 평가 기준이 다른 경우

```text
작성 Agent → 검토 Agent → 수정 요청 → 작성 Agent
```

작성과 검토의 목표가 명확히 다르고 검토 기준이 구체적일 때 유용합니다.

```text
작성 Agent 목표: 요구사항을 만족하는 초안을 만든다.
검토 Agent 목표: 사실성, 누락, 형식과 정책 위반을 검사한다.
```

단순히 Reviewer라는 이름을 추가한다고 품질이 자동으로 좋아지지는 않습니다. 검토 Checklist와 통과 조건이 필요합니다.

#### 하나의 Agent Context가 지나치게 복잡한 경우

한 Agent가 모든 문서, Tool Schema, 업무 규칙과 이전 결과를 받으면 중요한 지시를 놓치거나 불필요한 Tool을 선택할 수 있습니다. 분야별 Agent가 필요한 Context만 읽고 구조화된 결과만 Coordinator에게 전달하도록 나눌 수 있습니다.

### 6. Agent를 나누지 말아야 하는 신호

다음 이유만으로 Multi-Agent를 선택하면 복잡성만 늘어날 가능성이 높습니다.

- Tool이 많습니다.
- 처리 단계가 많습니다.
- LangGraph Node가 많습니다.
- 현실 조직에 부서가 여러 개 있습니다.
- 역할 이름을 여러 개 만들 수 있습니다.
- Multi-Agent가 더 고급 기술처럼 보입니다.
- Model을 여러 번 호출하면 품질이 좋아질 것 같습니다.

다음처럼 설명할 수 있는 구성 요소는 대개 Agent가 아니라 Tool이나 Workflow 단계면 충분합니다.

```text
입력이 들어오면 항상 같은 한 가지 작업을 수행한다.
다음 행동에 대한 판단 없이 결과만 반환한다.
별도의 목표, State와 종료 조건이 없다.
```

### 7. Single Agent와 Multi-Agent 비교

| 기준 | Single Agent | Multi-Agent |
| --- | --- | --- |
| 판단 주체 | 하나 | 여러 개 |
| 목표 | 하나의 공통 목표 | 역할별 하위 목표 |
| Context | 대부분 공유 | 역할별로 분리 가능 |
| Tool | 한 Agent가 여러 Tool 사용 | Agent별 Tool 집합 제한 가능 |
| State | 하나의 주요 State | Agent별 State와 공유 State |
| Model 호출 | 상대적으로 적음 | Agent 협업만큼 증가 |
| 실행 추적 | 비교적 단순 | 전달·충돌·재시도까지 추적 필요 |
| 테스트 | 입력별 Agent 행동 평가 | Agent별 평가 + 협업 조합 평가 |
| 적합한 문제 | 하나의 역할로 해결 가능한 목표 | 전문성·권한·Context 경계가 명확한 목표 |
| 기본 선택 | 우선 고려 | 근거가 있을 때 도입 |

### 8. 실무 판단 Checklist

#### Single Agent를 유지할 근거

- [ ] 전체 요청을 하나의 사용자 목표로 설명할 수 있는가?
- [ ] 하나의 Prompt와 Context로 판단 가능한가?
- [ ] 하나의 State로 실행을 설명할 수 있는가?
- [ ] Tool들이 같은 업무 영역에 속하는가?
- [ ] 역할별 권한 격리가 필요하지 않은가?
- [ ] 작업이 주로 순차적으로 실행되는가?
- [ ] Single Agent의 품질, 비용과 지연이 허용 범위인가?

대부분 `예`라면 Single Agent를 유지합니다.

#### Multi-Agent를 검토할 근거

- [ ] 역할마다 전문 지침과 참고 문서가 크게 다른가?
- [ ] Agent마다 독립적인 목표와 완료 조건이 있는가?
- [ ] 역할별 Tool 또는 데이터 권한을 격리해야 하는가?
- [ ] 작업들을 독립적으로 병렬 처리할 수 있는가?
- [ ] 작성과 검토처럼 결과 평가 기준이 다른가?
- [ ] 하나의 Context가 너무 커서 판단 품질이 떨어졌는가?
- [ ] Agent 분리 후 품질 향상을 측정할 평가 방법이 있는가?
- [ ] 증가하는 비용, 지연과 운영 복잡성을 감당할 수 있는가?

한두 항목만 해당한다면 함수, Tool 또는 Node 분리로 충분한지 먼저 확인합니다.

### 9. 권장 설계 순서

처음부터 Multi-Agent로 설계하지 않고 복잡성이 생긴 지점에서 단계적으로 확장합니다.

```text
1. 일반 Python 함수
   ↓
2. 외부 기능을 Tool로 분리
   ↓
3. 순서가 고정되어 있으면 Workflow
   ↓
4. 실행 중 다음 행동을 선택해야 하면 Single Agent
   ↓
5. Single Agent의 한계를 평가로 확인
   ↓
6. 필요한 역할만 별도 Agent로 분리
   ↓
7. Coordinator 또는 Workflow로 오케스트레이션
```

Multi-Agent는 Single Agent의 상위 단계가 아니라 **Single Agent의 명확한 한계를 해결하기 위한 분산 설계**입니다.

### 12. Multi-Agent의 비용과 위험

Agent를 나누면 전문성과 격리를 얻을 수 있지만 다음 비용도 함께 증가합니다.

- Model 호출 수와 사용 비용
- Agent 사이의 전달 지연
- 서로 다른 Agent 결과의 충돌
- 잘못된 작업 위임과 책임 불명확성
- 더 많은 Prompt와 Schema 유지보수
- 조합별 테스트 사례 증가
- 실행 Trace와 장애 분석의 복잡성
- 동일 정보를 여러 Agent가 반복 조회하는 낭비

따라서 Multi-Agent 도입 전후를 같은 평가 Scenario로 비교해야 합니다.

```text
정확도와 업무 완료율
Tool 선택 성공률
평균 Model 호출 수
평균 실행 시간과 비용
잘못된 권한 사용 횟수
재시도와 무한 반복 발생 여부
```

분리 후 품질 향상이 비용과 복잡성 증가보다 작다면 Single Agent가 더 좋은 설계입니다.

### 13. 최종 의사결정 규칙

```text
한 가지 작업만 수행한다
└─ Tool 또는 일반 함수

순서와 조건이 명확하다
└─ Workflow

하나의 목표에서 다음 행동을 동적으로 선택한다
└─ Single Agent + 여러 Tool

독립적인 목표·Context·권한·평가 기준이 여러 개다
└─ Multi-Agent 검토

보안·결제·승인·동시성처럼 결정적 보장이 필요하다
└─ Agent가 아니라 Backend Policy와 Workflow
```

가장 실용적인 원칙은 다음과 같습니다.

> Tool 수가 아니라 독립적인 목표, 판단, Context, 권한과 완료 조건의 경계가 있는지를 보고 Agent를 나눕니다.

기본 전략은 다음과 같습니다.

```text
가능하면 Single Agent
필요하면 Workflow로 통제
명확한 분리 근거가 생긴 역할만 Multi-Agent
중요한 업무 규칙과 권한은 Backend가 보장
```

먼저 `Single Agent + Multi-Tool + State`를 충분히 구현하고 평가한 다음, 실제 한계가 확인된 부분만 여러 Agent로 분리하는 것이 가장 안전합니다.

### 14. Agent별 권한 설계

Agent를 나누었다면 이름만 구분하지 말고 각 Agent의 실행 계약을 명시합니다.

| 항목 | 설명 |
| --- | --- |
| Goal | 이 Agent가 달성해야 하는 한정된 목표 |
| Allowed Tools | 호출할 수 있는 Tool Allowlist |
| Data Scope | 읽을 수 있는 사용자·조직·문서 범위 |
| Change Permission | 조회·초안·변경·금지 중 허용 범위 |
| Input Schema | 다른 Agent나 사용자에게 받을 구조화 입력 |
| Output Schema | 다음 단계로 전달할 구조화 결과 |
| Max Steps | 반복과 Model 호출의 상한 |
| Completion | 완료·대기·실패를 판단하는 조건 |

예를 들어 Multi-Agent 여행 시스템의 권한은 다음처럼 나눌 수 있습니다.

| Agent | Goal | 허용 Tool | 데이터 범위 | 변경 권한 |
| --- | --- | --- | --- | --- |
| Research Agent | 여행 근거 수집 | 날씨·장소·호텔 검색 | 공개 정보 | 없음 |
| Schedule Agent | 충돌 없는 일정 초안 | 캘린더 조회·초안 | 로그인 사용자 일정 | 초안만 |
| Booking Agent | 승인된 예약 요청 | 예약 조회·요청 | 선택한 예약 항목 | 사용자 승인 후 |

Coordinator가 작업을 위임했더라도 Worker의 권한이 자동으로 커지지 않아야 합니다. 다른 Agent의 메시지도 사용자 입력과 마찬가지로 검증되지 않은 데이터이므로 Tool Allowlist, Schema, 소유권과 승인 검사를 우회할 수 없습니다.

### 15. Agent 자율성 단계

| 단계 | Agent 행동 | 예시 | 필요한 통제 |
| ---: | --- | --- | --- |
| 0 | 답변만 생성 | 문서 요약 | 출력 검증 |
| 1 | 읽기 Tool 사용 | 날씨·RAG 검색 | Allowlist·데이터 범위 |
| 2 | 초안 생성 | 이메일·일정 초안 | 사용자 검토 가능성 |
| 3 | 변경 제안 | 일정 등록·메시지 전송 | 명시적 사용자 승인 |
| 4 | 제한된 자동 변경 | 승인된 반복 업무 | 한도·정책·Audit Log |
| 5 | 고위험 작업 | 결제·권한 변경 | 금지 또는 강한 인증·별도 통제 |

자율성은 Agent의 능력에 맞춰 최대한 높이는 값이 아닙니다. 업무 위험과 복구 가능성을 보고 필요한 최소 수준으로 정합니다.

## Single·Multi-Agent 기본 구분

### Single Agent란 무엇인가

Single Agent는 하나의 판단 주체가 사용자 요청을 이해하고, 필요한 Tool을 선택하고, Context를
관리하며, 최종 답변을 만드는 구조입니다.

```text
사용자 요청
   ↓
Travel Agent
   ├─ Weather Tool
   ├─ Place Tool
   ├─ Budget Tool
   └─ 최종 여행 계획
```

#### 장점

- 호출 흐름이 짧고 구현이 단순합니다.
- LLM 호출 수와 운영 비용이 상대적으로 작습니다.
- Context를 다른 Agent에게 전달하는 계약이 필요하지 않습니다.
- 오류가 발생했을 때 확인할 실행 지점이 적습니다.
- 작은 기능은 Prompt 하나를 수정해 빠르게 실험할 수 있습니다.

#### 한계

- 역할과 규칙이 늘어나면 System Prompt가 지나치게 커집니다.
- 날씨 조회 Agent가 결제 Tool까지 보는 것처럼 권한이 과도해질 수 있습니다.
- 작성과 검증을 같은 판단 주체가 수행하면 독립적인 평가가 어렵습니다.
- 하나의 Context에 불필요한 개인정보와 업무 데이터가 섞일 수 있습니다.
- 한 영역의 실패가 전체 요청 실패로 이어질 수 있습니다.

Single Agent의 Prompt가 길다는 이유만으로 즉시 분리하지는 않습니다. 먼저 Tool 함수 분리,
Prompt 정리, 결정적인 Python Workflow로 해결할 수 있는지 확인합니다.

### Multi-Agent란 무엇인가

Multi-Agent 구조에서는 독립된 Goal, Instructions, Context, Tool 권한, 평가 기준을 가진 여러
Agent가 각자의 결과를 만듭니다.

```text
Weather Agent → 날씨 근거
Place Agent   → 장소 후보
Budget Agent  → 예상 비용
Safety Agent  → 위험 검토
```

Agent가 여러 개 있다고 자동으로 협업이 되는 것은 아닙니다. 위 네 결과를 각각 출력하고
프로그램이 끝난다면 이는 여러 독립 Agent의 실행입니다. 실행 순서, 결과 전달, Join, 실패,
종료를 통제하는 Orchestrator가 있어야 Multi-Agent Orchestration이라고 부를 수 있습니다.

```text
여러 독립 Agent                   Multi-Agent Orchestration

요청 → Weather Agent → 결과       요청 → Orchestrator
요청 → Place Agent   → 결과                ├→ Weather Agent
요청 → Budget Agent  → 결과                ├→ Place Agent
                                              ├→ Budget Agent
전체 결과·종료를 관리하는 주체 없음          └→ Join Agent → 최종 결과
```

### Single Agent와 Multi-Agent 비교

| 비교 기준 | Single Agent | Multi-Agent |
| --- | --- | --- |
| 판단 주체 | 하나 | 역할별로 여러 개 |
| Goal | 하나의 넓은 Goal | Agent별 좁고 독립적인 Goal |
| Prompt | 커질 수 있지만 한곳에서 관리 | 짧아지지만 Agent별 관리 필요 |
| Context | 한 Agent가 전체 Context 사용 | 필요한 Context만 역할별 전달 가능 |
| Tool 권한 | 한 Agent에 권한이 모이기 쉬움 | Agent별 Allowlist 적용 가능 |
| 평가 | 생성자와 평가자가 같을 수 있음 | Evaluator 역할을 독립시킬 수 있음 |
| 병렬 실행 | 내부 Tool 수준에서 별도 설계 | 독립 Agent 결과를 병렬화하기 쉬움 |
| 호출 비용 | 일반적으로 작음 | Agent·조정·Join 호출만큼 증가 |
| 지연 시간 | 흐름이 짧음 | 순차 단계와 Join 때문에 늘 수 있음 |
| 실패 지점 | 비교적 적음 | Agent·Provider·Handoff·Join마다 증가 |
| 추적 | 한 흐름 | Agent별 Trace와 전체 Correlation 필요 |
| 적합한 상황 | 작고 응집된 업무 | 책임·권한·평가 기준이 실제로 분리된 업무 |

### Agent를 분리할 수 있는 근거

다음 항목 중 하나가 있다고 반드시 분리하는 것은 아니지만, 두 가지 이상이 명확하면
Multi-Agent 후보로 검토합니다.

| 분리 근거 | 예시 |
| --- | --- |
| 독립 Goal | 날씨 조사와 예산 검증의 완료 기준이 다름 |
| 전문 지식 | 법률 검토와 콘텐츠 작성에 서로 다른 지침 필요 |
| Context 격리 | 날씨 Agent에 결제 정보가 필요하지 않음 |
| Tool 권한 격리 | 조회 Agent와 환불 실행 Agent의 권한이 다름 |
| 독립 평가 | 작성 Agent와 보안 Reviewer를 분리해야 함 |
| 병렬 가능 | 날씨·장소·예산 조사가 서로 의존하지 않음 |
| 책임 이전 | 배송 상담에서 환불 담당자에게 업무를 넘김 |
| 장애 격리 | 장소 검색 실패와 예산 계산 성공을 분리해 처리 |

반대로 단순 계산, 형식 변환, 키워드 분류처럼 결과가 결정적인 작업은 새 Agent보다 Python
함수나 Tool이 더 적합합니다. 모든 함수를 Agent라고 부르면 책임 경계가 오히려 흐려집니다.

### Orchestrator가 담당해야 하는 것

AI Agent는 전문 판단과 결과 생성을 담당하고, 결정적으로 통제해야 하는 항목은 Python
Orchestrator가 담당합니다.

| AI Agent가 잘하는 일 | Python Orchestrator가 보장할 일 |
| --- | --- |
| 자연어 분류·요약·초안 작성 | 허용 Agent와 Tool 목록 |
| 비정형 결과 해석 | 실행 순서와 필수 입력 |
| 전문 역할의 의견 생성 | 최대 단계·최대 반복·Timeout |
| 평가 이유와 수정 제안 | Schema 검증·권한·종료 조건 |

LLM에게 “적절히 반복하다 끝내라”라고만 지시하면 무한 반복이나 예측하기 어려운 실행이 생길
수 있습니다. 최대 반복 횟수, 허용 Handoff 대상, 필수 Join 결과, 실패 시 종료 이유는 코드와
계약으로 제한합니다.
