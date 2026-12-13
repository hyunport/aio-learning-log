# AI 서비스 로그 대시보드·Redis·SSE

## 프로젝트 목표와 기능

### 교과목 단위 프로젝트

| 항목 | 내용 |
| --- | --- |
| 교과목 | 웹 서비스 기초 및 AI 백엔드 개발 |
| 단위 프로젝트 | 실시간 로그 대시보드 인터페이스 |
| 주제 | AI 서비스 로그 분석 및 운영 대시보드 구축 |
| 권장 시간 | 24시간 |

### 프로젝트 목표

```text
1. 백엔드, DB, UI 통합 아키텍처 구현 및 배포
2. 사용자 로그 및 서비스 데이터 수집, 저장 구조 구현
3. 실시간 데이터 시각화 및 운영 대시보드 구현
4. 로그 기반 서비스 품질 개선 및 운영 최적화
```

### 필수 기능

| 기능 | 설명 |
| --- | --- |
| 로그 생성 API | 사용자의 요청, AI 응답, 오류, 응답 시간 같은 이벤트를 저장합니다. |
| 로그 조회 API | Supabase DB에 저장된 최근 로그와 요약 데이터를 조회합니다. |
| Upstash Redis 이벤트 전달 | 새 로그가 생성될 때 Upstash Redis로 이벤트를 전달합니다. |
| SSE 스트리밍 | Upstash Redis 이벤트를 FastAPI SSE endpoint로 프론트엔드에 전달합니다. |
| Streamlit 대시보드 | 실시간 로그, 최근 로그 테이블, level별 차트를 표시합니다. |
| 피드백 기록 | 사용자 피드백을 저장하고 AI 답변 품질 개선 기준을 정리합니다. |

## DB·Redis·SSE 역할

실시간 로그 대시보드는 DB, Upstash Redis, SSE의 역할을 구분해야 이해하기 쉽습니다.

### 역할 구분

| 구성요소 | 역할 |
| --- | --- |
| Supabase DB | 로그와 피드백을 영구 저장합니다. 과거 로그 조회와 통계 집계에 사용합니다. |
| Upstash Redis | 새 로그 이벤트를 빠르게 전달합니다. 실시간 화면 표시의 이벤트 통로로 사용합니다. |
| SSE | FastAPI가 프론트엔드로 실시간 이벤트를 보내는 HTTP 스트리밍 방식입니다. |
| Streamlit | 로그 테이블, 차트, 실시간 이벤트 영역을 표시합니다. |

### 기본 흐름

```text
사용자 또는 서비스 이벤트 발생
-> POST /logs
-> Supabase DB에 저장
-> Upstash Redis publish
-> GET /stream/logs SSE endpoint
-> Streamlit 실시간 로그 영역에 표시
```

### 왜 DB만으로는 부족한가요?

DB는 데이터를 안전하게 저장하고 조회하는 데 좋습니다. 하지만 새 이벤트가 생길 때마다 화면에 즉시 알려 주는 용도로는 Upstash Redis 같은 이벤트 통로가 더 단순합니다.

DB만 사용할 수도 있습니다.

```text
Streamlit이 2~3초마다 GET /logs 호출
```

하지만 이 방식은 진짜 스트리밍이라기보다 주기적 조회입니다.

### 왜 Upstash Redis를 사용하나요?

Upstash Redis는 로컬 설치 없이 새 로그 이벤트를 빠르게 전달하기 좋습니다. 이 과정에서는 복잡한 Redis 운영보다 다음 감각을 익히는 데 집중합니다.

```text
로그 저장은 DB
실시간 알림은 Upstash Redis
화면 전달은 SSE
```

### SSE와 WebSocket 차이

| 항목 | SSE | WebSocket |
| --- | --- | --- |
| 방향 | 서버 -> 클라이언트 단방향 | 양방향 |
| 구현 난이도 | 비교적 단순 | 상대적으로 복잡 |
| 적합한 경우 | 로그, 알림, 진행 상태 표시 | 채팅, 게임, 양방향 협업 |

이번 프로젝트는 서버가 새 로그를 화면에 보내면 충분하므로 SSE를 사용합니다.

### 수업용 fallback

Upstash Redis URL이 아직 준비되지 않은 환경에서도 실습이 멈추지 않도록 예제 backend는 메모리 큐 fallback을 제공합니다.

```text
REDIS_URL 있음 -> Upstash Redis publish/subscribe 사용
REDIS_URL 없음 -> 임시 메모리 큐로 SSE 동작 확인
```

최종 설명에서는 Upstash Redis를 기본 구성 요소로 다루되, 수업 진행 안정성을 위해 fallback이 있다는 점을 안내합니다.

## 통합 구조

### 필수 구현 범위

| 항목 | 기준 |
| --- | --- |
| Supabase DB 저장 | 서비스 로그와 피드백 데이터를 테이블에 저장합니다. |
| Upstash Redis 이벤트 전달 | 새 로그 이벤트를 Upstash Redis로 publish하고 SSE source로 사용합니다. |
| FastAPI SSE endpoint | `/stream/logs`에서 실시간 로그 이벤트를 전송합니다. |
| Streamlit 대시보드 | 실시간 로그 영역, 최근 로그 테이블, 간단한 차트를 표시합니다. |
| 산출물 작성 | API 설계 문서, 화면 설계서, 데이터베이스 설계서, 대시보드 구현 결과물을 작성합니다. |

### 선택 구현 범위

| 항목 | 설명 |
| --- | --- |
| 실제 배포 | FastAPI -> Render, Upstash Redis -> Upstash, Streamlit -> Streamlit Community Cloud 흐름을 적용합니다. |
| AI 로그 요약 | 로그 목록을 기반으로 운영 원인 또는 개선 포인트를 요약합니다. |
| 고급 Redis Stream | Pub/Sub 대신 Redis Stream으로 이벤트를 보존합니다. |
| 사용자별 권한 | Supabase Auth/RLS를 적용해 사용자별 로그 조회를 제한합니다. |

### Upstash Redis 실행 기준

04 프로젝트의 기본 실습 기준은 Upstash Redis입니다. 이번 과정에서는 로컬 Redis를 설치하지 않습니다. 다만 Upstash 계정 생성이나 URL 준비가 늦어져도 실습 흐름이 멈추지 않도록 예제 backend는 memory fallback을 제공합니다.

```text
REDIS_URL 있음 -> Upstash Redis publish/subscribe 사용
REDIS_URL 없음 -> 임시 memory fallback으로 SSE 흐름 확인
```

최종 산출물에는 Upstash Redis를 연결했는지, 또는 수업 진행상 임시 fallback으로 시연했는지를 명확히 적습니다.

### 제외 범위

```text
Grafana/Prometheus
Docker Compose 운영 환경
AWS 배포
GitHub Actions CI/CD
Auto Healing 운영 자동화
```

위 내용은 멀티 에이전트 운영 과정에서 더 깊게 다룹니다.

## 실습의 fallback 조건

### Upstash Redis와 fallback

이 실습의 기본 경로는 Upstash Redis입니다. `REDIS_URL`에 Upstash의 `rediss://...` URL이 있으면 backend는 Upstash Redis publish/subscribe를 사용합니다. `REDIS_URL`이 비어 있으면 수업 중 실습이 멈추지 않도록 임시 메모리 큐로 SSE 흐름을 확인합니다.

```text
REDIS_URL 있음 -> Upstash Redis 기반 실시간 이벤트
REDIS_URL 없음 -> 임시 메모리 큐 기반 실시간 이벤트
```

최종 프로젝트 설명에서는 Upstash Redis를 기본 구성 요소로 다룹니다.

#### `REDIS_URL`과 `UPSTASH_REDIS_REST_URL/TOKEN` 차이

Upstash는 Redis에 연결하는 방법을 크게 두 가지로 제공합니다.

| 구분 | Redis protocol 방식 | REST API 방식 |
| --- | --- | --- |
| 사용하는 환경 변수 | `REDIS_URL` | `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` |
| 값의 형태 | `rediss://default:password@host:port` | `https://...upstash.io` + token |
| Python 라이브러리 | `redis`, `redis.asyncio` | `upstash-redis` 또는 HTTP client |
| 연결 방식 | Redis client가 서버에 연결해서 명령 실행 | HTTP 요청으로 Redis 명령 실행 |
| 잘 맞는 예 | pub/sub, queue, 실시간 이벤트 구독 | cache, session, rate-limit, 간단한 key/value 조회 |
| 이번 실습 사용 여부 | 사용 | 사용하지 않음 |

이번 01 실습은 `/stream/logs`에서 새 로그 이벤트를 계속 기다리는 SSE 예제입니다. backend가 Redis pub/sub 채널을 구독해야 하므로 Redis protocol 방식인 `REDIS_URL=rediss://...`를 사용합니다.

반대로 `UPSTASH_REDIS_REST_URL`과 `UPSTASH_REDIS_REST_TOKEN`은 HTTP 요청으로 Redis 명령을 실행할 때 사용합니다. 예를 들어 “질문에 대한 AI 답변을 캐시에 저장”, “사용자 세션 값 저장”, “1분에 몇 번 호출했는지 rate-limit 확인” 같은 예제에 더 잘 맞습니다.

이 REST 방식은 AI 백엔드 과정의 Redis 캐시와 세션 단원에서 TTL cache로 먼저 다뤘습니다. 04 미니 프로젝트에서는 그 흐름을 필요에 따라 cache, session, rate-limit 기능으로 확장한다고 이해하면 됩니다.

따라서 최종 미니 프로젝트에서는 두 방식이 모두 필요할 수 있습니다.

```text
실시간 로그 스트리밍, pub/sub -> REDIS_URL
캐시, 세션, rate-limit -> UPSTASH_REDIS_REST_URL + UPSTASH_REDIS_REST_TOKEN
```

단, 01 실습을 실행하는 데는 `REDIS_URL`만 사용합니다.
