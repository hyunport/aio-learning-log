# 로그 대시보드의 API·화면·DB 설계 사례

## API 설계 샘플

### API 설계 원칙

- URL은 리소스 중심으로 명명합니다.
- HTTP Method는 의미에 맞게 사용합니다.
- 오류 응답은 공통 형식을 따릅니다.
- Request/Response 모델은 Pydantic 기준으로 정의합니다.

### Endpoint 목록

| Method | URL | 설명 | Request | Response |
| --- | --- | --- | --- | --- |
| GET | `/health` | 백엔드 상태 확인 | 없음 | 상태 정보 |
| POST | `/logs` | 서비스 로그 생성 | `LogCreate` | `LogItem` |
| GET | `/logs` | 최근 서비스 로그 조회 | query: `limit` | `list[LogItem]` |
| GET | `/logs/summary` | level별 로그 수 조회 | 없음 | `list[LogSummary]` |
| GET | `/stream/logs` | SSE 실시간 로그 스트림 | 없음 | `text/event-stream` |
| POST | `/feedback` | AI 답변 피드백 저장 | `FeedbackCreate` | `FeedbackItem` |
| GET | `/feedback` | 피드백 목록 조회 | 없음 | `list[FeedbackItem]` |

### 표준 에러 응답

```json
{
  "status_code": 400,
  "error_code": "INVALID_REQUEST",
  "message": "요청 데이터가 올바르지 않습니다.",
  "detail": {
    "field": "message",
    "reason": "message는 비어 있을 수 없습니다."
  }
}
```

### 예외 처리 규칙

| 상황 | HTTP Status | error_code | 처리 |
| --- | --- | --- | --- |
| 요청 필드 누락 | 422 | `VALIDATION_ERROR` | FastAPI/Pydantic 검증 오류를 사용자 메시지로 표시 |
| 로그를 찾을 수 없음 | 404 | `LOG_NOT_FOUND` | 상세 조회 시 안내 메시지 반환 |
| Supabase 연결 실패 | 500 | `DATABASE_ERROR` | backend 로그 기록 후 오류 응답 |
| Redis 연결 실패 | 503 | `REDIS_UNAVAILABLE` | 메모리 fallback 또는 재시도 안내 |
| SSE 연결 실패 | 503 | `STREAM_ERROR` | 프론트엔드에서 재연결 안내 |

### Pydantic 모델 예시

```python
class LogCreate(BaseModel):
    level: str = Field(default="info", examples=["info"])
    source: str = Field(default="chat-api", examples=["chat-api"])
    message: str = Field(min_length=1, examples=["AI 응답 생성 완료"])
    request_path: str | None = Field(default="/chat")
    status_code: int | None = Field(default=200)
    latency_ms: int | None = Field(default=120)
    metadata: dict = Field(default_factory=dict)
```

### 체크리스트

- [ ] 엔드포인트 URL이 리소스 중심으로 일관되게 명명되었다.
- [ ] HTTP Method가 GET/POST/PUT/DELETE 의미에 맞게 사용되었다.
- [ ] 표준화된 에러 응답 포맷이 정의되었다.
- [ ] 4xx/5xx 예외 상황별 처리 규칙이 문서화되었다.
- [ ] Request/Response용 Pydantic 모델이 필수/선택 필드를 명확히 정의한다.
- [ ] 타입 힌트와 예시값이 포함되어 있다.
- [ ] 중첩 JSON은 nested 모델 또는 명확한 dict 구조로 표현된다.

## 화면 설계 샘플

### 화면 목록

| 화면 | 목적 | 주요 컴포넌트 |
| --- | --- | --- |
| 메인 대시보드 | 전체 상태와 주요 지표 확인 | metric, chart, realtime log area |
| 로그 입력 | 테스트용 서비스 로그 생성 | form, selectbox, text_area, button |
| 로그 상세 | 단일 로그의 상세 정보 확인 | table, json viewer |
| 피드백 입력 | AI 답변 품질 개선 피드백 기록 | rating, text_area, button |
| 설정/상태 | API_BASE_URL, backend 상태 확인 | text, button, status message |
| 에러 화면 | API 연결 실패 또는 입력 오류 안내 | warning, error, retry button |

### 메인 대시보드 와이어프레임

```text
┌────────────────────────────────────────────┐
│ AI 서비스 실시간 로그 대시보드              │
├───────────────┬───────────────┬────────────┤
│ 전체 로그 수   │ 에러 로그 수    │ 평균 응답시간 │
├────────────────────────────────────────────┤
│ 실시간 로그 스트림                          │
│ - 13:01 info chat-api AI 응답 완료          │
│ - 13:02 error llm-api Gemini 호출 실패      │
├────────────────────────────┬───────────────┤
│ 최근 로그 테이블             │ level별 차트    │
└────────────────────────────┴───────────────┘
```

### 디자인 기준

| 항목 | 기준 |
| --- | --- |
| 버튼 | 주요 동작은 명확한 텍스트 버튼으로 표시 |
| 입력폼 | 로그 level, source, message를 한 영역에 배치 |
| 테이블 | 최근 로그는 최신순으로 표시 |
| 차트 | level별 개수, 상태코드 분포를 간단히 표시 |
| 색상 | error/warning/info 상태를 구분하되 과도한 색 사용은 피함 |
| 여백 | 지표, 로그, 차트 영역을 구분해 읽기 쉽게 배치 |

### 사용자 액션과 시스템 반응

| 사용자 액션 | 시스템 반응 |
| --- | --- |
| 로그 생성 버튼 클릭 | POST `/logs` 호출 후 성공/실패 메시지 표시 |
| 최근 로그 새로고침 | GET `/logs` 호출 후 테이블 갱신 |
| 실시간 보기 클릭 | GET `/stream/logs` 연결 후 새 이벤트 표시 |
| 피드백 저장 | POST `/feedback` 호출 후 저장 결과 표시 |
| 백엔드 상태 확인 | GET `/health` 호출 후 JSON 표시 |
| API 오류 발생 | `st.error`로 원인 표시 |

### 체크리스트

- [ ] 모든 화면의 와이어프레임이 누락 없이 작성되었다.
- [ ] 정보 계층구조가 논리적이다.
- [ ] 버튼, 입력폼, 테이블, 차트 스타일이 일관된다.
- [ ] 클릭, 호버, 스크롤, 필터, 새로고침 같은 사용자 액션의 시스템 반응이 정의되었다.
- [ ] API 호출 중 로딩 상태와 실패 상태가 정의되었다.

## DB 설계 샘플

### 테이블 목록

| 테이블 | 역할 |
| --- | --- |
| `realtime_service_logs` | AI 서비스 요청, 응답, 오류, 성능 로그 저장 |
| `ai_answer_feedback` | AI 답변 품질 개선을 위한 사용자 피드백 저장 |

### 논리 ERD

```text
realtime_service_logs
  1 ─── 0..N ai_answer_feedback
```

하나의 서비스 로그에는 여러 피드백이 연결될 수 있습니다. 피드백은 특정 로그 없이도 저장할 수 있도록 `log_id`를 nullable로 둘 수 있습니다.

### 물리 ERD

#### realtime_service_logs

| 컬럼 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| `id` | uuid | PK, default `gen_random_uuid()` | 로그 식별자 |
| `level` | text | NOT NULL, default `info` | info/warning/error |
| `source` | text | NOT NULL, default `backend` | 로그 발생 위치 |
| `message` | text | NOT NULL | 로그 메시지 |
| `request_path` | text | nullable | API 경로 |
| `status_code` | integer | nullable | HTTP 상태 코드 |
| `latency_ms` | integer | nullable | 응답 시간 |
| `metadata` | jsonb | NOT NULL, default `{}` | 추가 정보 |
| `created_at` | timestamptz | NOT NULL, default `now()` | 생성 시각 |

#### ai_answer_feedback

| 컬럼 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| `id` | uuid | PK, default `gen_random_uuid()` | 피드백 식별자 |
| `log_id` | uuid | FK, nullable | 연결된 서비스 로그 |
| `rating` | integer | CHECK 1~5 | 사용자 평가 점수 |
| `comment` | text | nullable | 사용자 의견 |
| `improvement_note` | text | nullable | 개선 메모 |
| `created_at` | timestamptz | NOT NULL, default `now()` | 생성 시각 |

### 3NF 점검

- [ ] 각 테이블은 하나의 주제만 가진다.
- [ ] 반복되는 그룹이 없다.
- [ ] 일반 컬럼은 기본키에만 종속된다.
- [ ] 로그와 피드백은 별도 테이블로 분리되어 데이터 중복을 줄인다.

### 체크리스트

- [ ] 테이블이 3정규화 기준으로 설계되었다.
- [ ] 데이터 중복이 최소화되었다.
- [ ] 삽입/갱신/삭제 이상현상을 줄일 수 있다.
- [ ] 논리 ERD와 물리 ERD가 모두 작성되었다.
- [ ] 테이블명, 컬럼, PK/FK가 명확하다.
- [ ] 모든 컬럼의 데이터 타입, 제약조건, 기본값, 코멘트가 정의되었다.
