# Handoff·Context·책임 상태 전이

## 계약과 Handoff 용어

### Contract

각 Agent는 다음을 문서와 Pydantic Schema로 정의합니다.

- 역할
- 입력
- 출력
- 허용 Tool
- 금지 행동
- 실패 형식

### Handoff

Handoff는 전체 대화 복사가 아니라 다음 담당자에게 필요한 최소 Context와 책임을
전달하는 작업입니다.

금지 항목:

- API Key와 Secret
- 필요하지 않은 개인정보
- 다른 사용자의 데이터
- 이미지 원본과 큰 Base64 데이터

## Handoff의 책임 이전

### 함수 호출과 Handoff의 차이

함수 호출은 계산을 요청하고 결과를 돌려받는 기술적 동작입니다. Handoff는 현재 Agent가 수행하던 **책임을 다음 Agent에게 명시적으로 넘기는 일**입니다.

```text
Weather Agent
→ 실제 날씨 결과에서 최소 Context 선택
→ Handoff Envelope 생성
→ YAML 경로 + Python Guard
→ Itinerary Agent 수락
→ 책임 소유권 변경
```

좋은 Handoff에는 다음 내용이 있습니다.

- 누가 누구에게 넘기는가
- 어떤 책임을 넘기는가
- 다음 Agent가 꼭 알아야 하는 최소 Context
- 같은 사용자와 Task인지 확인할 ID
- 전체 흐름을 추적할 trace ID
- 반복 인계를 제한할 hop count

대화 전체, API Key, 비밀번호, 내부 프롬프트는 넘기지 않습니다. Context가 많을수록 정확해지는 것이 아니라 비용·정보 유출·잘못된 판단 가능성도 함께 커집니다.

### Handoff Envelope

| 필드 | 의미 |
| --- | --- |
| `handoff_id` | 중복 인계 방지 ID |
| `task_id` | 같은 업무 실행인지 확인 |
| `trace_id` | 전체 실행 Event 연결 |
| `from_agent`, `to_agent` | 현재 책임자와 인수 대상 |
| `responsibility` | 이전할 업무 책임 |
| `context` | 대상이 꼭 알아야 하는 최소 정보 |
| `context_version` | Context 계약 변경 추적 |
| `user_id` | 다른 사용자 데이터 혼입 방지 |
| `hop_count` | 순환·무한 Handoff 제한 |
| `status` | 제안부터 완료·실패까지의 상태 |

### Python + YAML 책임 분리

`handoff_policies.yaml`에는 반복되는 허용 경로와 Context 목록을 선언합니다.

```yaml
weather_to_itinerary:
  from_agent: weather_agent
  to_agent: itinerary_agent
  required_context: [destination, days, weather_summary]
  optional_context: [weather_cautions, transport, food_restriction]
  max_hops: 3
```

Python Guard는 다음 항목을 최종 통제합니다.

- 현재 사용자와 Handoff 사용자가 같은가?
- 현재 `owner_agent`가 `from_agent`와 같은가?
- YAML Registry에 허용된 경로인가?
- 필수 Context가 모두 있는가?
- 허용되지 않은 값이나 민감정보가 포함되지 않았는가?
- 같은 `handoff_id`를 이미 처리했는가?
- 최대 Hop을 넘지 않았는가?

YAML을 수정했다고 보안 검증이 자동으로 우회되어서는 안 됩니다.

### 책임 상태 전이

```text
proposed → validated → accepted → transferred → completed
                       └→ rejected
                                      └→ failed
```

`validated`는 데이터와 정책이 유효하다는 뜻일 뿐 책임 이전 완료가 아닙니다. 이 Lab은
대상 Agent가 유효한 결과 계약을 반환한 것을 수락으로 보고 그 뒤에 Shared State의
`owner_agent`를 변경합니다. 거절되거나 수락 전에 실패하면 원래 Agent가 책임을 유지합니다.

### Event와 운영 확장

이 과정은 Event를 Python 목록으로 확인합니다. 미니 프로젝트에서는 같은 Event를
Redis Stream과 SSE에 연결할 수 있습니다.

```text
handoff_proposed → handoff_validated → handoff_accepted
→ ownership_transferred → target_agent_completed 또는 target_agent_failed
```

SSE는 Event 전달 수단이며 상태 저장소가 아닙니다. Redis Hash Snapshot이나 영속 저장소가
현재 책임자와 최종 상태를 별도로 보존해야 합니다.

### Handoff와 Multi Agent Orchestration의 관계

Handoff는 Orchestration 전체가 아닙니다. Orchestrator는 어떤 Handoff가 가능한지, 다음 Agent를 실행할지, 실패하면 종료할지, 전체 Task가 끝났는지를 통제합니다. Agent가 “다음 Agent에게 넘기겠다”고 말해도 Python Guard가 허용하지 않으면 실행되지 않습니다.
