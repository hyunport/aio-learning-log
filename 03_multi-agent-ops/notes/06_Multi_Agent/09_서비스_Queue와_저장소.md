# Multi-Agent 서비스·Queue·Redis·PostgreSQL

## 서비스 구조와 저장소 책임

앞 과정에서 만든 Multi-Agent 협업, Guardrail, 평가와 Retry를 실제 서비스 형태로 실행하고 내부 상태를 관찰합니다. 핵심 질문은 다음과 같습니다.

> 사용자 요청 하나가 어느 Agent와 Provider를 거쳤고, 지금 어디까지 실행됐으며, 왜 실패했는가?

### 전체 학습 흐름

```text
01 Structured Logging
→ 02 Trace Context
→ 03 Agent·Provider Status
→ 04 Liveness·Readiness
→ 05 Redis Live State
→ 06 PostgreSQL History
→ 07 Operations Dashboard
```

### 관측 정보의 차이

| 개념 | 답하는 질문 | 예시 |
| --- | --- | --- |
| Log | 어떤 사건이 발생했는가? | `weather_completed` |
| Trace | 한 요청이 어떤 경로를 지났는가? | Backend → Worker → Agent |
| State | 지금 어디까지 실행됐는가? | `running`, 60% |
| Health | 요청을 처리할 준비가 됐는가? | Redis·PostgreSQL 연결 |
| History | 과거 실행에서 무슨 일이 있었는가? | 실패 Task와 전체 Event |
| Metric | 전체적으로 얼마나 자주 발생하는가? | 상태별 Task 수, Agent 실패 수 |

### 실제 서비스 구조

```text
Streamlit :8508
→ FastAPI :8000
   ├─ POST /api/tasks → Redis Queue
   ├─ GET Live State → Redis
   ├─ GET History·Summary → PostgreSQL
   └─ GET Health → Redis·PostgreSQL

Worker
→ Redis Queue에서 Task 수신
→ 실제 Supervisor·Worker LLM 실행
→ Redis 현재 상태 갱신
→ PostgreSQL Task·Trace 영구 저장
```

Backend는 오래 걸리는 LLM을 직접 실행하지 않습니다. `202 Accepted`는 완료가 아니라 Queue에 접수되었다는 뜻입니다.

### Redis와 PostgreSQL의 책임

| Redis | PostgreSQL |
| --- | --- |
| Queue | 완료·실패 Task 이력 |
| 현재 상태와 Progress | 시간순 Trace Event |
| 현재 Agent | 운영 집계의 원본 |
| 멱등성 Key | TTL 이후에도 필요한 감사 이력 |

Redis Key는 `mini08:` Prefix를 사용하고 PostgreSQL은 `mini_multi_agent_08` Schema를 사용합니다.

### 주요 API

| Method | Path | 역할 |
| --- | --- | --- |
| GET | `/health` | 전체 의존성 상태 |
| GET | `/health/live` | Backend Process 생존 여부 |
| GET | `/health/ready` | Redis·PostgreSQL 준비 여부 |
| POST | `/api/tasks` | Task Queue 접수 |
| GET | `/api/tasks/{task_id}` | Redis 현재 상태 |
| GET | `/api/tasks/{task_id}/history` | PostgreSQL 영구 Trace |
| POST | `/api/tasks/{task_id}/decision` | 승인 또는 거절 |
| GET | `/api/operations/live` | 현재 Redis Task |
| GET | `/api/operations/history` | 최근 PostgreSQL Task |
| GET | `/api/operations/summary` | 상태·Agent별 운영 집계 |

### 화면 메뉴

```text
과정 안내
Task 실행
Live Executions
Execution History
Operations Dashboard
Health Check
```

Task 실행 화면은 Redis를 1초마다 폴링합니다. 승인 대기, 완료, 거절 또는 실패에 도달하면 폴링을 종료합니다.
