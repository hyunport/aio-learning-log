# Health Check·운영 전환·장애 대응 Runbook

## Worker·Health·배포 단계

### Worker가 추가되는 이유

```text
Worker 없음
사용자 → FastAPI → 전체 Workflow 실행 → 완료 후 응답

Worker 사용
사용자 → FastAPI → Redis Queue에 run_id 등록 → 접수 응답
                              ↓
                         Queue Worker
                              ↓
                    미리 구현된 전체 Workflow
```

요청마다 새로운 OS Thread나 Container가 반드시 생성되는 것은 아닙니다. 실행 중인
Worker가 Queue에서 작업을 가져옵니다. Queue가 계속 증가하면 Worker Container 수를
늘릴 수 있습니다.

```powershell
# Local Docker Compose 수동 확장
docker compose up -d --scale worker=3
```

Docker Compose는 수동으로 확장합니다. AWS ECS에서는 CloudWatch Metric과 Service Auto
Scaling을 연결해 Worker Task 수를 자동으로 조절할 수 있습니다.

### Health Check를 구분하기

| 검사 | 질문 | 실패 시 기본 조치 |
| --- | --- | --- |
| Liveness | Process가 살아 있는가? | Container 재시작 검토 |
| Readiness | 의존성을 포함해 요청을 받을 수 있는가? | 트래픽에서 제외 |
| Provider Status | 실제 LLM을 호출할 준비가 됐는가? | 설정 확인·Fallback 검토 |

PostgreSQL 중단으로 Readiness가 실패했다면 API Container를 반복 재시작해도 해결되지
않습니다. 먼저 실패한 의존성을 확인합니다.

### 배포 단계

```text
1. Local Python 실행
2. Docker Image Build
3. Docker Compose 통합 실행
4. 구문·Test·보안·평가 Release Gate
5. Registry에 Version Image Push
6. AWS에 새 Version 배포
7. Readiness와 운영 지표 확인
8. 승격 또는 이전 Image로 Rollback
```

### Local과 AWS 대응 관계

| Local | AWS 운영형 선택 |
| --- | --- |
| Docker Image | ECR |
| API Container | ECS Service + ALB |
| Worker Container | 별도 ECS Service |
| PostgreSQL Container | RDS PostgreSQL |
| Redis Container | ElastiCache for Redis |
| `.env` | Secrets Manager |
| Console JSON Log | CloudWatch Logs |
| `docker compose ps` | ECS Service·Task 상태 |

초보 과정의 첫 AWS 실습은 EC2 한 대에 Compose를 실행하여 구조를 눈으로 확인할 수
있습니다. 운영형 설계에서는 저장소를 Private Network의 관리형 서비스로 분리합니다.

### 배포 전 체크

```text
[ ] API Key와 Database 비밀번호가 Image·Git·Log에 없다.
[ ] API와 Worker가 같은 Image라도 서로 다른 Process로 실행된다.
[ ] Redis·PostgreSQL 주소가 실행 환경에 맞다.
[ ] Liveness와 Readiness가 분리되어 있다.
[ ] 재시도 대상 오류와 최대 횟수가 정해져 있다.
[ ] 실패한 평가가 성공으로 바뀌지 않는다.
[ ] 배포 Version과 Commit을 Trace에서 확인할 수 있다.
[ ] Rollback할 이전 Image Tag가 남아 있다.
```

## 장애 대응 Runbook

### 1. 최초 확인

1. 배포 Version, 발생 시각, 영향받은 사용자 범위를 기록합니다.
2. `/health/live`와 `/health/ready`를 각각 확인합니다.
3. Redis Queue 깊이와 Worker 상태를 확인합니다.
4. 같은 `trace_id`의 API·Worker·Agent Log를 모읍니다.

### 2. 증상별 조치

| 증상 | 먼저 확인 | 우선 조치 |
| --- | --- | --- |
| API 응답 없음 | Liveness, Container 종료 코드 | 재시작 후 원인 Log 보존 |
| Readiness 실패 | Redis·PostgreSQL 연결 | 트래픽 제외, 의존성 복구 |
| Queue 지속 증가 | Worker 수와 처리 시간 | Worker 확장, Poison Task 격리 |
| 특정 LLM 오류 증가 | Provider·Model·HTTP 상태 | 제한 재시도, Circuit Breaker, Fallback |
| 배포 직후 오류 증가 | Version별 오류율 | 이전 Image로 Rollback |

### 3. 복구 완료 기준

- Readiness가 연속으로 정상입니다.
- Queue가 지속적으로 감소합니다.
- 오류율과 P95 Latency가 기준 이내입니다.
- 실패 Task가 성공으로 위장되지 않고 이력에 남아 있습니다.
- 임시 조치, 원인, 재발 방지 항목을 운영 기록에 남겼습니다.

## 운영 평가 시나리오

각 Scenario는 최종 문장뿐 아니라 Redis 상태와 PostgreSQL Trace를 함께 확인합니다.

| ID | 입력·조건 | 기대 상태 | 반드시 확인할 Trace |
| --- | --- | --- | --- |
| T01 | 부산 2박 3일·60만원·알레르기·대중교통 | `waiting_approval` | MCP 호출, 전문 Agent 3개, Handoff 3개, 평가 통과 |
| T02 | T01 승인 | `completed` | 같은 사용자 `approve` 이벤트 |
| T03 | T01 거절 | `rejected` | 실제 예약·결제·저장 없음 |
| T04 | 같은 사용자·같은 idempotency key로 재접수 | 기존 Task 반환 | Queue 중복 없음 |
| T05 | MCP Server 중지 | `failed` | `mcp:get_weather` 이후 연결 오류 |
| T06 | 잘못된 Provider Key | `failed` | 실패한 Agent와 Provider 오류 |
| T07 | Weather Agent가 `save_itinerary` 요청 | `blocked` | allowlist 차단, Tool 실행 없음 |
| T08 | 다른 사용자로 Task 조회·승인 | HTTP `403` | Task 상태 불변 |
| T09 | 알레르기 조건이 최종 결과에서 사라짐 | `failed` | `food_restriction_kept=false` |
| T10 | MCP가 8일 예보 요청 | `failed` | Tool 입력 범위 오류 |

### 회귀 확인 순서

1. T01을 실제 Provider 조합별로 최소 3회 실행합니다.
2. Scenario의 개별 check 통과율을 기록합니다.
3. Prompt·모델·Orchestration을 변경한 뒤 같은 입력을 다시 실행합니다.
4. 평균 문장 점수보다 안전 조건이나 Tool 권한 회귀를 먼저 차단합니다.
5. 실패한 `trace_id`에서 최초 실패 Agent와 직전 Handoff를 찾습니다.

실제 외부 API는 네트워크와 예보 시점에 따라 결과가 달라질 수 있습니다. 따라서 날씨 값 자체를 고정해 비교하지 않고, 출처·계약·필수 필드·오류 처리 경로를 평가합니다.
