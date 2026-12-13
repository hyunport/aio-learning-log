# Mock·Stub·실제 Provider 연결과 API 계약

## Mock 사용 원칙

### 목적

API Key, 네트워크, 외부 서비스 상태와 무관하게 핵심 흐름을 학습하고 테스트합니다.

### 세 단계

```text
고정 Mock 결과
→ 실제 LLM + Mock Tool
→ 실제 LLM + 선택적 실제 조회 API
```

### Mock이 필요한 대상

- LLM 응답
- 날씨·숙소·관광지 Tool
- 예약 요청
- Vector Search
- 사용자 Memory 저장소

### 규칙

- Mock 결과에도 실제 응답과 같은 Schema를 사용합니다.
- 현재 기본 예제는 결정적인 정상 Mock 결과를 제공합니다.
- timeout, 빈 결과, 잘못된 Schema는 Lab과 테스트에서 실패 Mock으로 추가합니다.
- 테스트에서는 현재 날짜나 네트워크에 의존하지 않습니다.

### 정상 Mock과 실패 Mock

| 구분 | 목적 | 현재 과정에서의 위치 |
| --- | --- | --- |
| 정상 Mock | Agent 계약과 기본 흐름을 반복 검증 | 기본 예제와 Backend |
| timeout Mock | 제한 시간과 retry·fallback 검증 | Lab·테스트 확장 |
| 빈 결과 Mock | 정보 부족과 사용자 재질문 검증 | Lab·테스트 확장 |
| 잘못된 Schema Mock | Pydantic 검증 실패와 복구 검증 | Lab·테스트 확장 |
| Tool 실패 Mock | 부분 실패와 안전한 종료 검증 | Tool·평가 Lab |

Mock은 실제 서비스가 항상 성공한다고 가정하기 위한 것이 아닙니다. 먼저 정상
기준선을 만든 뒤 실패를 한 종류씩 통제해서 재현하는 도구로 사용합니다.

## 실행 모드와 실패 처리

Mock은 없애지 않습니다. Agent의 판단 과정과 API 계약을 빠르고 반복 가능하게
학습하는 기준선으로 사용합니다. 실제 연동은 같은 입력과 Schema를 유지한 채
교체하여 비용, 지연, 품질, 장애를 비교합니다.

| 학습 주제 | Mock/개념 예제 | 실제 연동 예제 | 확인할 차이 |
| --- | --- | --- | --- |
| LLM 호출 | 결정적 문자열 응답 | GPT·Gemini·Ollama | 지연, 비용, 응답 편차 |
| Structured Output | Pydantic 직접 생성 | Provider별 Schema 강제 | 검증 실패와 재시도 |
| Tool | 규칙 기반 선택 | LLM Tool Calling | 잘못된 Tool/인자 |
| RAG | 단어 기반 문서 검색 | Ollama embedding + pgvector | 검색 점수와 근거 |
| 단기 Memory | Python 객체 | Redis TTL | 만료와 복구 |
| 장기 Memory | Python 객체 | PostgreSQL | 사용자 격리와 삭제 |
| Workflow | 순차 함수 | LangGraph | 분기, 중단, 재개 |
| UI | 단위 스크립트 | FastAPI + Streamlit | 네트워크 오류와 상태 |

### 운영 규칙

1. API Key는 Backend `.env`에만 저장합니다.
2. Frontend는 Provider 이름만 전송합니다.
3. Provider 결과는 공통 Pydantic Schema로 검증합니다.
4. fallback은 기본적으로 끄고, 실습에서 명시적으로 켭니다.
5. 실제 예약·결제 Tool은 연결하지 않고 조회와 예약 초안까지만 다룹니다.
6. 정상 LLM 호출은 Provider, 모델, 지연 시간을 Trace에 기록합니다.
7. 현재 오류 응답은 FastAPI `detail` 형식이며, 실패 Trace의 Provider·모델·지연
   시간을 일관되게 기록하는 작업은 후속 확장 항목입니다.

### 실행 모드 구분

환경변수 하나가 모든 연동 방식을 결정하지 않습니다.

| 환경변수 | 역할 | 예 |
| --- | --- | --- |
| `APP_MODE` | 실제 외부 호출을 허용할지 결정 | `mock`, `real` |
| `LLM_PROVIDER` | 사용할 LLM Provider 선택 | `mock`, `openai`, `gemini`, `ollama` |
| `STORAGE_MODE` | Agent 실행과 Memory 저장소 선택 | `memory`, `postgres` |
| `LLM_FALLBACK_ENABLED` | Primary Provider 실패 시 fallback 허용 | `false`, `true` |
| `LLM_FALLBACK_PROVIDER` | fallback으로 사용할 Provider | `mock` |

예를 들어 `APP_MODE=real`만 설정해도 PostgreSQL이나 Ollama가 자동으로 실행되지는
않습니다. 선택한 Provider의 API Key 또는 Local 서비스와, 선택한 Storage의 연결
주소를 각각 준비해야 합니다.

### 권장 전환 순서

```text
APP_MODE=mock + LLM_PROVIDER=mock + STORAGE_MODE=memory
→ 실제 LLM + Memory 저장소
→ 실제 LLM + PostgreSQL
→ Primary Provider 실패 + 명시적 fallback
```

한 번에 한 축만 변경해야 실패 원인이 LLM, Database, Redis, 네트워크 중 어디에
있는지 구분할 수 있습니다.

## API 계약

### 구현 순서

```text
요청 JSON
→ 응답 JSON
→ Pydantic Schema
→ Mock Endpoint
→ Streamlit 연결
→ 실제 Agent 연결
```

### 공통 응답

```json
{
  "success": true,
  "data": {},
  "error": null,
  "trace_id": "trace-001"
}
```

### 현재 FastAPI 오류 응답

```json
{"detail": "출발 날짜를 확인해 주세요."}
```

성공 응답은 `ApiResponse`를 사용하고, 현재 오류는 FastAPI
`HTTPException`의 `detail` 형식을 사용합니다. Frontend의 `api_client.py`가
`detail`을 사용자가 이해할 수 있는 문장으로 변환합니다.

성공·오류를 완전히 같은 Envelope로 통일하는 작업은 후속 리팩터링 항목이며,
현재 구현에 존재하지 않는 `error.code`를 가정하지 않습니다.

## Agent 오류 확인

### 확인 순서

```text
현재 폴더
→ 가상환경
→ Python 실행 경로
→ requirements 설치
→ .env 위치
→ APP_MODE
→ Backend URL
→ 요청·응답 Schema
→ trace_id
```

### Agent가 종료되지 않을 때

- `iteration`이 증가하는지 확인합니다.
- `max_iterations`를 검사하는 분기가 있는지 확인합니다.
- 모든 조건 경로가 종료 또는 사용자 입력 대기로 연결되는지 확인합니다.

### Tool이 잘못 호출될 때

- Tool 이름과 설명이 겹치지 않는지 확인합니다.
- 입력 Schema의 필수 필드를 확인합니다.
- Tool 선택 결과와 실행 코드를 분리해 출력합니다.

### 실제 LLM 연결이 실패할 때

먼저 `APP_MODE=mock`으로 전체 흐름을 확인합니다. 그 후 API Key, 모델명, 네트워크, 사용량 제한을 확인합니다.
