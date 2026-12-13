# Memory·Conversation·RAG·사용자 격리

## Memory 구분과 전체 흐름

### 한 문장으로 이해하기

Memory는 모든 대화를 무조건 저장하는 기능이 아니라, 다음 요청에 필요하고 사용자가 확인·수정·삭제할 수 있는 상태와 선호를 관리하는 기능입니다.

### 네 가지를 먼저 구분하기

| 종류 | 예 | 보관 기간 | 대표 저장소 |
| --- | --- | --- | --- |
| 대화 기록 | 최근 질문과 답변 | 현재 대화 또는 정책 기간 | 메모리·PostgreSQL |
| 단기 상태 | 현재 Agent 단계 | TTL까지 | Redis |
| 장기 Memory | 교통·음식·숙소 선호 | 삭제 요청까지 | PostgreSQL |
| RAG 문서 | 환불·수하물 정책 | 문서 갱신까지 | PostgreSQL/pgvector |

Memory는 사용자와 대화의 상태이고, RAG는 외부 지식 문서를 검색합니다.

### 전체 흐름

```text
질문
→ 인증된 사용자 확인
→ 사용자 Memory 조회
→ 질문과 관련된 Memory 선택
→ 안전 정책 적용
→ Prompt에 필요한 Memory만 추가
→ 답변 생성
→ 사용한 Memory와 Trace 표시
```

처음부터 데이터베이스나 LLM을 연결하지 않습니다. Python 예제로 핵심 원리를 먼저
확인한 후 Redis, PostgreSQL, 실제 LLM 순서로 진행합니다.

### 학습 목표

- 대화 기록·단기 상태·장기 Memory·RAG를 구분합니다.
- 전체 대화 대신 최근 메시지와 요약을 사용합니다.
- 사용자별 Memory를 격리합니다.
- 필요한 Memory만 선택해 개인화 답변에 사용합니다.
- 민감정보와 허용되지 않은 항목을 저장하지 않습니다.
- Redis TTL과 PostgreSQL 영구 저장을 비교합니다.
- 사용자가 Memory를 확인·수정·삭제할 수 있게 합니다.
- Redis 원자 갱신과 PostgreSQL 대화 복원을 확인합니다.
- 실제 LLM이 사용한 Memory와 전체 Trace를 관찰합니다.

### 초보자가 자주 헷갈리는 점

- 대화 기록은 장기 선호와 다릅니다. 최근 대화는 Window로 제한할 수 있습니다.
- Redis는 영구 보관소가 아닙니다. TTL이 지나면 단기 상태가 사라집니다.
- PostgreSQL에 저장했다고 모두 Prompt에 넣지 않습니다. 질문과 관련된 항목만 고릅니다.
- 화면에서 받은 `user_id`는 운영 환경의 인증 정보가 아닙니다.
- RAG 문서는 여러 사용자가 참고하는 외부 지식이고, Memory는 사용자 또는 대화 상태입니다.

### 실패했을 때 확인할 순서

| 증상 | 주된 원인 | 해결 방법 |
| --- | --- | --- |
| `ModuleNotFoundError` | 가상 환경 미활성화 또는 패키지 미설치 | `.venv` 활성화 후 `pip install -r requirements.txt` |
| Redis 연결 거부 | Redis Container가 중지됨 | Redis 서비스 실행 후 6379 Port 확인 |
| PostgreSQL 연결 거부 | PostgreSQL Container가 중지됨 | 서비스 실행 후 5433 Port 확인 |
| `user_memories` 테이블 없음 | Schema를 적용하지 않음 | `Schema 적용` |
| Backend 연결 실패 | Uvicorn이 실행되지 않았거나 주소가 다름 | Backend 실행 후 `BACKEND_API_URL` 확인 |
| HTTP 409 | 오래된 Session version으로 갱신 | 최신 Session을 다시 조회하고 재시도 |
| HTTP 422 | 허용되지 않은 key 또는 잘못된 요청 | Allowlist와 요청 값을 확인 |
| HTTP 503 | Backend 내부 저장소 또는 LLM 연결 실패 | Backend Terminal의 원인 메시지 확인 |
| LLM 시간 초과 | 모델 로딩 또는 응답 지연 | Provider 상태와 `REQUEST_TIMEOUT_SECONDS` 확인 |

### 저장하지 않는 정보

- 비밀번호
- 카드번호와 인증번호
- 여권번호와 주민등록번호
- API Key와 Access Token
- 사용자가 저장에 동의하지 않은 민감정보

수업 예제는 저장 가능한 key를 Allowlist로 제한합니다.

### 운영 환경의 사용자 식별

예제의 `user_id`는 사용자 격리 원리를 보여주기 위한 수업용 값입니다. 실제 서비스에서는 요청 Body나 화면에서 받은 `user_id`를 그대로 신뢰하면 안 됩니다. Backend가 로그인 토큰이나 인증 Session에서 확인한 사용자 ID를 조회·수정·삭제 조건에 사용해야 합니다.
