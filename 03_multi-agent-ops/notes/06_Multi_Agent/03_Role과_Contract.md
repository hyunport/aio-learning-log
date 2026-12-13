# Agent Role·Task·입출력 Contract

## 역할·계약·업무 의미 검증

### Role과 Task의 차이

```text
Role
└─ Agent가 지속적으로 책임지는 전문 영역

Task
└─ 특정 요청에서 완료해야 하는 작업 단위
```

예를 들어 Budget Agent는 예산 계산이라는 Role을 가집니다. 특정 부산 여행 요청에서는
“60만 원을 교통·숙박·식비·예비비로 분배한다”라는 Task를 받습니다.

Task에는 최소한 다음 내용이 필요합니다.

- `task_id`: 추적할 작업 식별자
- `agent_id`: 작업 책임자
- `required_input`: 실행에 필요한 입력
- `expected_output`: 반환해야 하는 결과
- `completion_condition`: 완료를 판단하는 조건

### 공통 계약과 역할별 계약

모든 Agent가 공통으로 사용하는 Metadata는 협업 상태를 파악하는 데 도움이 됩니다.

```text
agent_id
completed
error
provider
model
latency
```

하지만 실제 업무 결과까지 하나의 `summary`에 넣으면 다음 Agent가 다시 문자열을
해석해야 합니다. 따라서 업무 결과는 역할별 계약으로 분리합니다.

| Agent | 역할별 계약 | 주요 필드 |
| --- | --- | --- |
| Weather Agent | `WeatherResult` | `forecast_summary`, `cautions`, `source_confirmed` |
| Place Agent | `PlaceResult` | `places`, `selection_reason` |
| Budget Agent | `BudgetResult` | `breakdown`, `total`, `currency` |
| Safety Agent | `SafetyResult` | `risks`, `required_actions` |
| Itinerary Agent | `ItineraryResult` | `day_plans`, `applied_constraints` |

### 형식 검증과 업무 의미 검증

```text
Agent JSON 결과
→ 형식 검증
   ├─ 필수 필드가 있는가?
   ├─ 타입이 맞는가?
   └─ 허용된 agent_id인가?
→ 업무 의미 검증
   ├─ 예산 합계가 일치하는가?
   ├─ 음수 금액이 없는가?
   └─ passed 상태와 issues가 모순되지 않는가?
→ 검증 성공 결과만 전달
```

Pydantic 검증 성공은 결과가 사실이라는 의미가 아닙니다. 외부 데이터의 사실성,
최신성, 출처 확인에는 Tool이 필요합니다. 이 폴더의 07 예제는 Tool을 사용하지 않으므로
Weather Agent가 `source_confirmed=False`를 반환하도록 명시하고, Place Agent의 후보도
실제 운영 전에 확인해야 한다고 표시합니다. 실제 날씨와 DB 근거는 아래 미니
프로젝트에서 연결합니다.

### 정보 부족과 실행 실패

| 상태 | 의미 | 다음 행동 |
| --- | --- | --- |
| `completed=True` | 필요한 결과가 준비됨 | 다음 Agent 실행 |
| `completed=False`와 정보 목록 | 사용자 입력이 부족함 | 추가 정보 요청 |
| `error` 존재 | Provider·Network·계약 오류 | 실패 정책 또는 재시도 |

정보가 부족한 상황에서 Agent가 값을 추측해 `completed=True`를 반환하지 않도록 계약과
Prompt를 함께 설계합니다.

### 검증된 결과 전달

검증된 결과 전달 예제는 가장 작은 Agent 연결 경계를 보여 줍니다.

```text
GPT Budget Agent
→ BudgetResult 검증
├─ 성공 → 검증된 Budget를 Gemma Itinerary Agent에 전달
└─ 실패 → Itinerary Agent를 실행하지 않고 Skip 기록
```

이 예제의 Python 코드는 아직 완전한 Orchestrator가 아닙니다. 계약을 통과한 결과만
다음 Agent가 소비한다는 원칙에 집중하며, 동적인 작업 분배는 Supervisor와 Routing 단원에서 학습합니다.

### 오류 확인

실제 Provider가 실패하면 성공 데이터로 바꾸지 않습니다. 출력에서 다음 값을
확인합니다.

- `provider_requested`: 요청한 논리 Provider
- `provider_used`: 실제 성공한 Provider 또는 `None`
- `model`: 호출한 Model
- `latency_ms`: 응답 또는 실패까지 걸린 시간
- `result`: 계약 검증을 통과한 결과 또는 `None`
- `error`: Provider·Network·계약 오류

`08`에서 Budget Agent가 실패하면 Trace에 다음 순서가 남고 Gemma는 호출되지 않습니다.

```text
budget_agent:started
budget_agent:contract_or_provider_failed
itinerary_agent:skipped
```

### 핵심

- Agent를 이름이 아니라 Goal, 책임, Non-goal로 분리합니다.
- Role은 지속적인 책임이고 Task는 특정 요청의 작업 단위입니다.
- Agent의 입력과 출력은 검증 가능한 계약으로 표현합니다.
- 공통 Metadata와 역할별 업무 결과를 구분합니다.
- 형식 검증과 업무 의미 검증은 서로 다른 단계입니다.
- 정보 부족과 실행 오류를 서로 다른 상태로 표현합니다.
- Provider가 달라도 Agent 계약은 유지합니다.
- 검증에 실패한 결과는 다음 Agent에게 전달하지 않습니다.
