# Auto Healing·멀티 에이전트 장애 복구 설계

## 프로젝트 범위와 장애 예시

### 주제

```text
에러 자가 치유(Auto Healing) 워크플로우
```

08 프로젝트는 운영 중인 AI 서비스에서 장애가 발생했다고 가정하고, 여러 Agent가 협업하여 장애를 분류하고 복구 전략을 선택하며, 복구 결과를 검증하는 구조를 만드는 미니 프로젝트입니다.

### 필수 목표

1. 에이전트 협업 시나리오 및 구조 설계
2. 장애 유형별 복구 로직 및 자동화 파이프라인 구현
3. 헬스체크, 재시도, 대체 경로 기반 장애 대응 흐름 구현
4. 서비스 배포 및 결과 검증

### 최소 구현 범위

| 영역 | 구현 내용 |
| --- | --- |
| backend | 장애 이벤트 접수, Health Check, 복구 결과 조회 API |
| worker | 장애 유형 분류, 복구 전략 선택, 복구 실행 또는 시뮬레이션 |
| frontend | 장애 이벤트 입력, 결과 확인 화면 |
| monitor | 운영 로그, 복구 상태, 파이프라인 상태 확인 화면 |
| docker | Dockerfile, Docker Compose 실행 구조 |
| ci/cd | GitHub Actions 기반 테스트와 빌드 검증 |
| deploy | AWS 배포 결과와 리소스 정리 기록 |

### 예시 장애 시나리오

| 장애 유형 | 예시 | 복구 전략 |
| --- | --- | --- |
| 네트워크 장애 | API timeout, 연결 끊김 | retry, timeout 조정, fallback endpoint |
| DB 장애 | 연결 실패, slow query | reconnect, connection pool 점검, read-only fallback |
| API 장애 | 5xx, rate limit | retry with backoff, cached response, 대체 API |
| LLM 장애 | 토큰 초과, 응답 불일치 | 프롬프트 축소, 모델 변경, 응답 검증 |
| 프롬프트 보안 | injection, jailbreak | 입력 필터링, tool 권한 제한, policy validation |

### 프로젝트 성공 기준

- 장애 이벤트를 입력하면 Agent 협업 흐름이 실행됩니다.
- Agent 역할과 Handoff Context가 문서화되어 있습니다.
- 장애 유형별 감지 기준과 복구 전략이 정리되어 있습니다.
- Docker Compose로 전체 서비스가 실행됩니다.
- GitHub Actions로 테스트와 빌드 검증이 수행됩니다.
- AWS 배포 결과, 로그 확인, 리소스 삭제 결과가 보고서에 남습니다.

## Agent 역할과 Handoff

### 권장 Agent 구성

| Agent | 책임 |
| --- | --- |
| Supervisor Agent | 장애 요청을 접수하고 전체 실행 순서를 조정합니다. |
| Diagnosis Agent | 장애 유형과 원인을 분류합니다. |
| Recovery Agent | 복구 전략을 선택합니다. |
| Executor Agent | 복구 명령 또는 시뮬레이션을 실행합니다. |
| Validation Agent | 복구 후 Health Check와 결과를 검증합니다. |
| Reporter Agent | 실행 결과와 다음 조치를 요약합니다. |
| Guardrail Agent | 위험한 작업, 민감 정보, 정책 위반 가능성을 확인합니다. |

### Handoff Context

Agent 간 작업 전달 시 아래 정보가 누락되지 않아야 합니다.

```json
{
  "incident_id": "inc-001",
  "service_name": "backend",
  "failure_type": "timeout",
  "severity": "medium",
  "current_agent": "diagnosis",
  "next_agent": "recovery",
  "previous_result": "backend response timeout",
  "allowed_actions": ["retry", "health_check"],
  "blocked_actions": ["delete_resource", "rotate_secret"],
  "retry_count": 0,
  "max_retry_count": 2
}
```

### 설계서에 반드시 들어갈 내용

- 아키텍처 구조 선택 이유
- 각 Agent의 역할과 책임 범위
- Agent 간 의존 관계
- Handoff Context 필드 정의
- 공유 상태와 중간 결과 저장 방식
- 실패 시 fallback 흐름
- 위험 작업 제한 기준

### 초보자가 흔히 빠뜨리는 부분

- Agent 이름만 있고 실제 책임이 겹치는 경우
- 실패했을 때 다음 Agent로 넘어가는 기준이 없는 경우
- Handoff Context에 이전 결과나 retry count가 없는 경우
- 복구 실행과 복구 검증을 같은 Agent가 모두 처리하는 경우
- 위험한 작업을 막는 Guardrail 기준이 없는 경우

## 장애 감지와 복구 흐름

Auto Healing은 장애를 자동으로 “마법처럼 해결”하는 기능이 아닙니다. 장애를 감지하고, 가능한 복구 전략을 선택하고, 결과를 검증하는 운영 흐름입니다.

### 기본 흐름

```text
장애 감지
-> 장애 유형 분류
-> 복구 전략 선택
-> 복구 실행 또는 시뮬레이션
-> Health Check
-> 성공/실패 기록
-> 실패 시 재시도 또는 fallback
```

### 장애 유형별 감지 기준

| 장애 유형 | 감지 기준 예시 | 복구 전략 예시 |
| --- | --- | --- |
| 네트워크 | timeout, connection refused | retry, backoff, fallback URL |
| DB | connection error, slow query | reconnect, pool size 점검, 쿼리 단순화 |
| API | 5xx, 429 rate limit | retry, 대체 API, 캐시 응답 |
| LLM | token limit, empty answer | prompt 축소, 모델 변경, 재요청 |
| Prompt 보안 | injection keyword, tool override 시도 | 입력 차단, tool 권한 제한, 관리자 검토 |

### 복구 결과에 남길 정보

```json
{
  "incident_id": "inc-001",
  "detected_failure": "api_timeout",
  "selected_strategy": "retry_with_backoff",
  "retry_count": 1,
  "recovery_status": "success",
  "validation_result": "health_check_passed",
  "next_action": "monitor for 10 minutes"
}
```

## 아키텍처 설계 샘플

### 1. 프로젝트 개요

| 항목 | 내용 |
| --- | --- |
| 프로젝트명 | Auto Healing Workflow Service |
| 목표 | 장애 이벤트를 분석하고 Agent 협업으로 복구 전략을 선택한다. |
| 핵심 기능 | 장애 접수, 유형 분류, 복구 전략 선택, 실행 결과 검증, 운영 로그 기록 |

### 2. 아키텍처 선택 근거

이 프로젝트는 중앙 제어형 멀티 에이전트 구조를 사용합니다. 장애 대응 과정에서는 실행 순서와 책임이 명확해야 하므로, Supervisor Agent가 전체 흐름을 제어하고 각 전문 Agent에게 작업을 전달하는 방식이 적합합니다.

선택 근거:

- 응답 속도: Supervisor가 필요한 Agent만 호출해 불필요한 반복을 줄입니다.
- 결정 일관성: 장애 분류와 복구 전략 선택 기준을 중앙 상태로 관리합니다.
- 장애 격리: Diagnosis, Recovery, Validation 역할을 분리해 특정 단계 실패를 추적하기 쉽습니다.

### 3. Agent 역할 정의

| Agent | 책임 | 입력 | 출력 |
| --- | --- | --- | --- |
| Supervisor Agent | 전체 실행 순서 결정 | 장애 이벤트 | 다음 Agent와 실행 계획 |
| Diagnosis Agent | 장애 유형 분류 | 장애 메시지, 서비스명 | failure_type, severity |
| Recovery Agent | 복구 전략 선택 | failure_type, retry_count | recovery_strategy |
| Executor Agent | 복구 실행 또는 시뮬레이션 | recovery_strategy | execution_result |
| Validation Agent | Health Check 검증 | execution_result | validation_result |
| Reporter Agent | 결과 요약 | 전체 상태 | 보고 메시지 |
| Guardrail Agent | 위험 작업 차단 | 요청 작업, tool 목록 | 허용/차단 판단 |

### 4. Handoff Context

```json
{
  "incident_id": "inc-001",
  "service_name": "backend",
  "failure_type": "timeout",
  "severity": "medium",
  "current_agent": "diagnosis",
  "next_agent": "recovery",
  "previous_result": "backend response timeout",
  "allowed_actions": ["retry", "health_check"],
  "blocked_actions": ["delete_resource", "rotate_secret"],
  "retry_count": 0,
  "max_retry_count": 2
}
```

### 5. 실행 흐름

```text
사용자 장애 이벤트 입력
-> Supervisor Agent
-> Diagnosis Agent
-> Guardrail Agent
-> Recovery Agent
-> Executor Agent
-> Validation Agent
-> Reporter Agent
-> Monitor 기록
```

### 6. 예외 흐름

| 상황 | 처리 방식 |
| --- | --- |
| 장애 유형을 분류하지 못함 | unknown_failure로 표시하고 수동 확인 요청 |
| retry_count 초과 | fallback 전략으로 전환 |
| 위험 작업 요청 | Guardrail Agent가 차단 |
| Health Check 실패 | Recovery Agent로 다시 전달 |

### 7. 상태 필드

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| incident_id | string | 장애 이벤트 식별자 |
| service_name | string | 장애가 발생한 서비스 |
| failure_type | string | 장애 유형 |
| severity | string | 심각도 |
| retry_count | int | 현재 재시도 횟수 |
| recovery_strategy | string | 선택된 복구 전략 |
| validation_result | string | 검증 결과 |
| final_status | string | 최종 상태 |
