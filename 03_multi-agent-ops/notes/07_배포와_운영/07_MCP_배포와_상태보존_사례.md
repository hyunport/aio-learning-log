# 날씨 MCP 서비스의 배포와 상태 보존 사례

## 기본 MCP 서비스 시나리오

### 이 실습에서 배우는 것

이 프로젝트는 처음으로 세 개의 Application Process를 각각 Container로 분리합니다.

| Process | 책임 | 다른 Process와 통신하는 방법 |
| --- | --- | --- |
| Frontend | 사용자 입력과 결과 표시 | Backend HTTP API 호출 |
| Backend Agent | 실행 순서 제어, MCP 호출, LLM 호출 | MCP Streamable HTTP·Cloud LLM HTTPS |
| Weather MCP | 실제 날씨 Tool 제공 | Open-Meteo HTTPS 호출 |

중요한 핵심은 `localhost`의 의미입니다. Container 안의 `localhost`는 Host PC가 아니라
그 Container 자신입니다. 따라서 Frontend는 `http://backend:8000`, Backend는
`http://weather-mcp:8010/mcp`처럼 Compose 서비스 이름을 사용합니다.

```text
Browser → Frontend :8501 → Backend Agent :8000
                              → Weather MCP :8010 (내부 전용)
                              → Open-Meteo 실제 날씨 API
                              → OpenAI 또는 Gemini
```

### 시나리오

사용자가 “서울 내일 날씨와 옷차림을 알려 줘”라고 입력합니다. Backend Agent는 MCP의
`get_weather` Tool로 실제 날씨 근거를 가져온 뒤 Cloud LLM이 답변을 만듭니다. Tool 결과 없이
온도·강수 정보를 만들어 내지 않습니다.

### 범위

| 포함 | 제외 |
| --- | --- |
| OpenAI 또는 Gemini, Open-Meteo, MCP | Ollama, Redis, PostgreSQL |
| Frontend·Backend·MCP Docker Compose | 대화 이력, Queue, Multi-Agent |
| Health Check, CI, EC2 배포 | 실제 예약·결제 |

MCP `8010`과 Backend `8000`은 Host·Security Group에 공개하지 않고, Browser는 Frontend
`8501`로만 접근합니다. CI는 실제 LLM·날씨 API를 호출하지 않고 Fake MCP·Fake LLM으로
계약을 검사합니다.

### 구현 순서

1. Backend·MCP·Frontend 구현
2. 로컬 Compose와 Health Check
3. CI: Test·Compose 검사·Image Build
4. EC2·Security Group·Docker·배포용 `.env` 준비
5. production 승인형 GitHub Actions 최초 자동 배포
6. 선택 실습: 장애 진단이 필요할 때만 EC2에서 수동 Compose 확인

## 상태 기반 서비스의 차이

### 학습 목표와 05와의 차이

| 구분 | 05 Stateless | 06 Stateful |
| --- | --- | --- |
| 실행 진행 상태 | 저장하지 않음 | Redis에 저장하고 Frontend가 Polling |
| 같은 날씨 재조회 | 매번 MCP 호출 | Redis Cache 사용(기본 600초) |
| 완료 이력 | 저장하지 않음 | PostgreSQL에 영구 저장 |
| Compose | 하나 | Infrastructure와 Application 분리 |
| 재배포 | 전체 실행 가능 | Application만 교체하고 데이터 유지 |

이 과정의 핵심은 Redis와 PostgreSQL의 역할을 구분하는 것입니다. Redis에는 자주 읽지만 오래
보관할 필요가 없는 진행 상태와 Cache를 저장하고, PostgreSQL에는 운영 이력으로 남겨야 하는
완료 결과를 저장합니다.

```text
Browser → Frontend → Backend Agent → Weather MCP → Open-Meteo
                         ├→ Redis: 진행 상태·날씨 Cache
                         ├→ PostgreSQL: 완료 실행 이력
                         └→ OpenAI 또는 Gemini
```

### 시나리오

사용자가 “서울 내일 날씨와 옷차림을 알려 줘”라고 입력합니다. Backend Agent는 MCP의
`get_weather` Tool로 실제 날씨 근거를 가져온 뒤 Cloud LLM이 답변을 만듭니다. Tool 결과 없이
온도·강수 정보를 만들어 내지 않습니다.

### 범위

| 포함 | 제외 |
| --- | --- |
| OpenAI 또는 Gemini, Open-Meteo, MCP | Ollama |
| PostgreSQL 실행 이력·Redis 상태와 Cache | Worker Queue, Multi-Agent |
| Health Check, CI, EC2 배포 | 실제 예약·결제 |

PostgreSQL·Redis·MCP는 외부에 공개하지 않습니다. CI는 실제 저장소 대신 Fake Store를
사용하며, CD는 인프라 Container를 재시작하지 않고 Application만 교체합니다.

### 구현 순서

1. Backend·MCP·Frontend 구현
2. 로컬 Compose와 Health Check
3. CI: Test·Compose 검사·Image Build
4. 05에서 사용한 EC2와 Docker 실행 환경 재사용
5. 05 Application을 직접 확인한 뒤 중지
6. EC2 자원과 06 전용 `.env` 준비
7. production 승인형 GitHub Actions로 Infrastructure와 Application 자동 배포
8. Application 재배포 후 PostgreSQL·Redis 상태 보존 검증

### 10단계: 배포 후 데이터 보존 검증

EC2에서 두 Compose 상태를 따로 확인합니다.

```bash
cd ~/weather-stateful
docker compose -f compose.infrastructure.yml ps
docker compose -f compose.application.yml ps
docker compose -f compose.application.yml logs --tail=100 weather-mcp backend frontend
curl --fail http://127.0.0.1:8000/health/ready
```

PostgreSQL의 기존 실행 이력을 조회합니다.

```bash
docker compose -f compose.infrastructure.yml exec database psql -U agent_user -d agent_db -c "SELECT run_id, city, provider, created_at FROM weather_agent.runs ORDER BY created_at DESC LIMIT 10;"
```

배포 전 실행 이력이 남아 있고, 배포 후 새 요청도 추가되면 상태 보존 배포가 성공한 것입니다.
Redis Key도 확인할 수 있습니다.

```bash
docker compose -f compose.infrastructure.yml exec redis redis-cli --scan --pattern "weather:*"
```

## 인프라·앱 배포 흐름과 복구

### 3. 배포 흐름

```text
개인 브랜치 Push 또는 Pull Request
→ Fake MCP·LLM Backend Test
→ Compose 검사
→ Frontend·Backend·MCP Image Build
→ main 병합
→ 같은 CI 재실행·성공
→ production 승인
→ EC2 Source 복사·Application Compose만 실행
→ /health/ready 성공
```

### 4. EC2 확인과 복구

```bash
cd ~/weather-stateful
docker compose -f compose.infrastructure.yml ps
docker compose -f compose.application.yml ps
docker compose -f compose.application.yml logs --tail=100 weather-mcp backend frontend
curl --fail http://127.0.0.1:8000/health/ready
```

배포 후 문제가 있으면 GitHub에서 마지막 정상 Commit으로 되돌린 새 Commit을 만든 뒤 같은
승인 절차로 다시 배포합니다. 이 입문 예제는 Blue/Green이나 자동 Rollback을 구현하지 않습니다.
