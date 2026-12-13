# Redis 캐시·세션·TTL

## Redis 개념과 흐름

### Redis를 먼저 이렇게 이해합니다

Supabase는 오래 보관해야 하는 데이터를 저장하는 곳입니다.

예:

- 사용자 정보
- 학습 노트
- 대화 이력
- 서비스 로그

Redis는 짧게 보관하고 빠르게 꺼내 쓰는 임시 저장소입니다.

예:

- 같은 질문에 대한 임시 AI 답변 캐시
- 잠깐 유지할 화면 상태
- 일정 시간 동안의 요청 횟수
- 중복 요청 방지용 값

이 단원에서는 “임시 AI 답변 캐시”만 실습합니다.

### 1단계. Redis SET, GET, TTL 확인

확인할 흐름:

1. `SET`으로 값을 저장합니다.
2. `GET`으로 값을 다시 조회합니다.
3. `TTL`로 값이 몇 초 뒤 사라지는지 확인합니다.

TTL은 Time To Live의 줄임말입니다. Redis에 저장한 값이 얼마나 오래 살아 있을지 정하는 시간입니다.

### 2단계. FastAPI에서 Redis 캐시 사용

먼저 상태를 확인합니다.

```text
GET /health
```

그다음 같은 질문을 두 번 호출합니다.

```text
GET /ai/mock-answer?question=Redis 캐시는 언제 쓰나요?
```

첫 번째 호출은 `cached: false`가 나옵니다. Redis에 저장된 답변이 없어서 새 mock 답변을 만들기 때문입니다.

두 번째 호출은 `cached: true`가 나옵니다. 같은 질문의 답변을 Redis에서 바로 꺼내 쓰기 때문입니다.

캐시를 지우고 다시 확인하고 싶다면 아래 endpoint를 사용합니다.

```text
DELETE /ai/mock-answer-cache?question=Redis 캐시는 언제 쓰나요?
```

### 이 단원에서 하지 않는 것

아래 내용은 중요하지만 초반 실습에서는 제외합니다.

| 제외한 내용 | 뒤에서 다루는 이유 |
|---|---|
| rate limit | FastAPI, Redis, 사용자 식별 기준을 함께 알아야 해서 초보자에게 흐름이 복잡합니다. |
| session 저장 | 로그인, JWT, 만료 정책을 함께 봐야 해서 Auth 흐름 이후가 더 적절합니다. |
| cache-aside 패턴 | 데이터베이스 조회와 캐시 갱신 전략을 함께 설계해야 합니다. |

이번 단원에서는 Redis가 “짧게 저장했다가 빠르게 꺼내 쓰는 곳”이라는 감각을 만드는 것이 목표입니다.

### 자주 막히는 지점

| 증상 | 확인할 것 |
|---|---|
| `401 Unauthorized` | `UPSTASH_REDIS_REST_TOKEN` 값이 올바른지 확인합니다. |
| `404` 또는 연결 오류 | Upstash Console에서 REST URL을 다시 복사합니다. |
| Swagger에서 `cached`가 계속 `false` | 질문 문장이 매번 달라지는지 확인합니다. 캐시는 같은 key일 때만 재사용됩니다. |
| 한글 질문이 이상하게 보임 | 예제는 URL 인코딩을 처리합니다. 브라우저 주소창보다 Swagger에서 먼저 확인합니다. |

### 정리 질문

- Supabase에 저장할 데이터와 Redis에 저장할 데이터는 어떻게 다른가요?
- TTL이 없으면 Redis 캐시에 어떤 문제가 생길 수 있나요?
- AI API 호출 결과를 캐시하면 비용과 응답 속도에 어떤 영향을 줄 수 있나요?

## 저장 위치와 Cache Hit·Miss

### 저장 위치 기준

| 데이터 | 권장 저장 위치 | 이유 |
|---|---|---|
| 사용자 프로필 | Supabase | 나중에 다시 조회해야 하는 영구 데이터입니다. |
| 대화 이력 | Supabase | 사용자가 과거 대화를 다시 볼 수 있어야 합니다. |
| 서비스 로그 | Supabase | 오류 분석과 운영 기록에 필요합니다. |
| 60초짜리 AI 답변 캐시 | Upstash Redis | 잠깐만 빠르게 재사용하면 충분합니다. |
| 중복 요청 방지 key | Upstash Redis | 뒤 과정에서 확장할 수 있는 임시 데이터 예시입니다. |

### Redis Key 예시

```text
cache:answer:{question_hash}
cache:answer:{user_id}:{question_hash}
```

### Cache Hit와 Cache Miss

```text
cache hit:
1. Redis에 값이 있다.
2. Supabase나 LLM API를 다시 호출하지 않는다.
3. Redis 값을 바로 반환한다.

cache miss:
1. Redis에 값이 없다.
2. Supabase나 LLM API를 호출한다.
3. 결과를 Redis에 TTL과 함께 저장한다.
4. 결과를 사용자에게 반환한다.
```

### 원칙

- Redis에는 오래 보관해야 하는 원본 데이터를 저장하지 않습니다.
- Redis key에는 TTL을 설정해 자동 만료되게 합니다.
- 민감한 개인정보나 API key는 Redis에 저장하지 않습니다.
- 영구 보관, 검색, 분석이 필요한 데이터는 Supabase에 저장합니다.

## Upstash 접속 방식

### 3. REST URL과 REST Token

Upstash Redis 상세 화면에서 REST API 정보를 확인합니다.

보통 아래 값이 있습니다.

```text
UPSTASH_REDIS_REST_URL
UPSTASH_REDIS_REST_TOKEN
```

`.env` 예시:

```env
UPSTASH_REDIS_REST_URL=https://your-redis.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-upstash-token
```

REST Token은 비밀번호처럼 다룹니다.

### 4. REDIS_URL

일부 예제는 Redis Pub/Sub 또는 일반 Redis client 연결을 위해 `REDIS_URL`을 사용합니다.

예시:

```env
REDIS_URL=rediss://default:password@host:port
```

### 5. REST URL/TOKEN과 REDIS_URL 차이

| 항목 | 사용 방식 | 주로 쓰는 곳 |
| --- | --- | --- |
| `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN` | HTTPS REST API 호출 | TTL 캐시, 간단한 get/set |
| `REDIS_URL=rediss://...` | Redis 프로토콜 연결 | Pub/Sub, SSE 이벤트 전달, redis-py |

02 과정의 기본 Redis 예제는 REST URL/TOKEN을 주로 사용합니다.

04 미니 프로젝트의 SSE 실시간 로그 이벤트 전달은 `REDIS_URL`을 사용할 수 있습니다.

### 6. 보안 기준

```text
REST Token은 GitHub에 올리지 않습니다.
REDIS_URL에 포함된 password도 GitHub에 올리지 않습니다.
.env.example에는 예시 값만 둡니다.
화면 캡처에 token 전체가 보이지 않게 합니다.
```
