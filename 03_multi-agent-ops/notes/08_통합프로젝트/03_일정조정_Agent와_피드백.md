# 일정 조정 Agent·StateGraph·자기 성찰의 설계 예시

## 프로젝트 개요

### 주제

복합 API 연계 일정 조정 에이전트

### 문제 상황

여러 사람이 참여하는 회의나 상담 일정을 잡을 때는 참석자, 날짜 범위, 회의 길이, 선호 시간, 이미 잡힌 일정 같은 정보를 함께 확인해야 합니다.

일정 조정 에이전트는 사용자의 요청을 읽고, 필요한 정보를 파악하고, 일정 데이터 조회 Tool을 호출한 뒤 가능한 시간을 제안합니다. 정보가 부족하거나 일정이 충돌하면 바로 답을 꾸며내지 않고 추가 질문, 대체 제안, fallback 응답을 만들어야 합니다.

### 필수 흐름

```text
사용자 요청 입력
-> 요청 분석
-> 필요한 Tool 결정
-> Tool 호출
-> Tool 결과 검증
-> 오류 또는 정보 부족 판단
-> 재시도, 추가 질문, fallback, 최종 응답
```

### 필수 구현 기준

| 항목 | 기준 |
| --- | --- |
| Agent 구조 | LangGraph StateGraph를 사용합니다. |
| Tool | 2개 이상의 Tool을 구현합니다. |
| 상태 관리 | 요청, 메시지, Tool 결과, 오류 횟수, 반복 횟수, 최종 답변을 State에 저장합니다. |
| 오류 처리 | Tool 선택 오류, 파라미터 누락, 데이터 부족, 응답 불일치를 감지합니다. |
| 자기 성찰 | 오류 원인을 분석하고 재시도 또는 fallback 전략을 선택합니다. |
| 문서화 | 에이전트 아키텍처 설계서와 시험 결과 보고서를 작성합니다. |

## StateGraph 설계 예시

### 권장 StateGraph 흐름

```text
START
-> analyze_request
-> decide_tool
-> call_tool
-> review_result
-> reflect_or_answer
-> END
```

### Node 역할 예시

| Node | 역할 |
| --- | --- |
| `analyze_request` | 사용자 요청에서 참석자, 날짜 범위, 회의 길이, 제약 조건을 추출합니다. |
| `decide_tool` | 현재 State를 보고 어떤 Tool이 필요한지 결정합니다. |
| `call_tool` | 선택된 Tool을 실행하고 결과를 State에 저장합니다. |
| `review_result` | Tool 결과가 충분한지, 최종 답변과 충돌하지 않는지 검증합니다. |
| `reflect_or_answer` | 오류가 있으면 수정 전략을 고르고, 충분하면 최종 응답을 만듭니다. |

### State 필드 예시

| 필드 | 타입 예시 | 설명 |
| --- | --- | --- |
| `messages` | `list[dict]` | 사용자와 Agent의 대화 기록입니다. |
| `user_request` | `str` | 현재 처리할 사용자 요청입니다. |
| `participants` | `list[str]` | 일정 조정 대상자입니다. |
| `date_range` | `str` | 사용자가 요청한 날짜 범위입니다. |
| `required_tools` | `list[str]` | 필요하다고 판단한 Tool 목록입니다. |
| `tools_called` | `list[str]` | 실제 호출한 Tool 목록입니다. |
| `tool_results` | `dict` | Tool 실행 결과입니다. |
| `error_count` | `int` | 오류 또는 재시도 횟수입니다. |
| `iteration` | `int` | Agent 반복 실행 횟수입니다. |
| `reflection_notes` | `list[str]` | 자기 성찰 결과입니다. |
| `final_answer` | `str` | 사용자에게 보여줄 최종 응답입니다. |

### 분기 조건 예시

| 조건 | 다음 흐름 |
| --- | --- |
| 참석자 또는 날짜가 없음 | 추가 질문 생성 |
| 일정 조회가 필요함 | `call_tool` |
| Tool 결과가 비어 있음 | fallback 또는 대체 날짜 제안 |
| Tool 결과와 답변이 불일치함 | `reflect_or_answer`에서 수정 |
| 오류 횟수가 기준 이상임 | 안전한 fallback 응답 후 종료 |

## Tool과 API 시나리오

### 기본 Tool 예시

| Tool | 입력 | 출력 | 실패 상황 |
| --- | --- | --- | --- |
| `check_calendar_tool` | 참석자, 날짜 범위 | 참석자별 일정 목록 | 참석자 누락, 날짜 범위 누락 |
| `find_available_slot_tool` | 일정 목록, 회의 길이 | 가능한 시간 후보 | 가능한 시간이 없음 |
| `draft_invitation_tool` | 선택 시간, 참석자 | 초대 메시지 초안 | 선택 시간이 없음 |
| `summarize_decision_tool` | Tool 결과, 제약 조건 | 결정 근거 요약 | 결과가 불충분함 |

### Mock data로 시작하는 이유

실제 Calendar API를 처음부터 연결하면 인증, API Key, 권한, 쿼터, 네트워크 오류 때문에 Agent 흐름을 이해하기 전에 막힐 수 있습니다.

따라서 프로젝트 초반에는 다음 순서로 진행합니다.

```text
Mock 일정 데이터 준비
-> Tool 함수 단독 실행
-> LangGraph Node에서 Tool 호출
-> Tool 결과를 State에 저장
-> 최종 응답 생성
-> 실제 API 연결은 선택 확장
```

### Tool 설계 질문

- 이 Tool이 없으면 Agent가 문제를 해결할 수 없는가?
- 입력값은 State에서 가져올 수 있는가?
- 출력값은 다음 Node가 바로 사용할 수 있는가?
- 실패했을 때 재시도할 것인가, fallback할 것인가?
- Tool 결과가 최종 답변에 어떻게 반영되는가?

### API 연결 선택 예시

| API | 적용 예시 |
| --- | --- |
| Google Calendar API | 실제 일정 조회 |
| Notion API | 프로젝트 일정 또는 회의록 조회 |
| 공공 API | 휴일, 날씨, 교통 정보 반영 |
| 자체 FastAPI | 팀이 만든 일정 데이터 API 연결 |

실제 API 연결은 필수가 아닙니다. 필수는 Tool 흐름과 Agent 판단 구조를 설명하고 검증하는 것입니다.

## 자기 성찰과 피드백

Self-Reflection은 Agent가 자신의 결과를 검토하고, 오류가 있으면 수정 전략을 선택하는 흐름입니다.

### 감지할 오류 유형

| 오류 유형 | 예시 | 감지 기준 |
| --- | --- | --- |
| 할루시네이션 | Tool 결과에 없는 시간을 제안함 | 최종 답변과 `tool_results` 비교 |
| Tool 선택 오류 | 일정 조회 없이 답변을 생성함 | `required_tools`와 `tools_called` 비교 |
| 파라미터 누락 | 참석자나 날짜 없이 Tool 호출 | Tool 입력값 검증 |
| 응답 불일치 | 불가능한 시간을 가능하다고 말함 | 후보 시간 목록과 최종 답변 비교 |
| 데이터 부족 | 가능한 시간이 없음 | `available_slots`가 비어 있음 |

### 피드백 루프

```text
오류 감지
-> 원인 분석
-> 수정 전략 선택
-> 재실행 또는 fallback
-> 결과 검증
-> 최종 응답
```

### 수정 전략 예시

| 상황 | 전략 |
| --- | --- |
| 파라미터 누락 | 사용자에게 추가 질문 |
| Tool 선택 오류 | `decide_tool` 노드로 되돌아감 |
| Tool 일시 실패 | 1회 재시도 후 fallback |
| 일정 충돌 | 대체 날짜 또는 회의 시간 축소 제안 |
| 응답 불일치 | Tool 결과만 사용하도록 응답 재생성 |

## 평가 시나리오와 지표

### 필수 테스트 시나리오

| 시나리오 | 입력 예시 | 기대 결과 |
| --- | --- | --- |
| 정상 일정 요청 | "민수, 지영과 내일 30분 회의 잡아줘" | 가능한 시간 제안 |
| 정보 부족 | "회의 잡아줘" | 참석자나 날짜를 추가 질문 |
| 일정 충돌 | 모든 참석자가 가능한 시간이 없음 | 대체 날짜 또는 시간 축소 제안 |
| Tool 오류 | 일정 조회 Tool 실패 | 재시도 또는 fallback |
| 응답 불일치 | Tool 결과와 답변이 다름 | Self-Reflection 후 수정 |

### 평가 지표 예시

| 지표 | 의미 |
| --- | --- |
| task_completion_rate | 요청을 끝까지 처리한 비율 |
| tool_selection_accuracy | 필요한 Tool을 올바르게 선택한 비율 |
| response_consistency_score | Tool 결과와 최종 응답이 일치하는 정도 |
| average_retry_count | 평균 재시도 횟수 |
| fallback_rate | fallback으로 종료된 비율 |

### 비교 방식

Self-Reflection 적용 전후를 비교합니다.

| 버전 | 설명 |
| --- | --- |
| v1 | 기본 Tool 호출만 있는 버전 |
| v2 | 오류 감지와 재시도 추가 |
| v3 | Self-Reflection과 fallback 추가 |

보고서에는 완벽한 수치보다 **어떤 오류가 있었고, 어떻게 수정했고, 결과가 어떻게 좋아졌는지**가 드러나는 것이 중요합니다.
