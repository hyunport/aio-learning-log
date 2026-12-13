# 프로젝트 검증 및 평가 보고서

## 1. 종합 평가

전체 구조는 FastAPI의 `router → service → schema/core` 계층으로 적절히 분리되어 있고, 현재 자동 테스트 7개는 모두 통과했습니다. 다만 외부 API·DB 예외와 공통 오류 응답 계약이 구현되지 않아 운영 안정성은 아직 부족합니다.

**종합 점수: 68/100 — 기본 구조는 양호하지만 예외 처리와 타입 계약 보강 필요**

## 2. 우선 수정해야 할 문제

### 2.1. [높음] 외부 서비스 예외가 처리되지 않음

Gemini 및 Supabase 호출 오류가 별도의 처리 없이 전파되어 모두 500 오류가 될 수 있습니다.

- `app/services/chat_service.py:10`
- `app/services/product_service.py:9`

API 키 누락, 네트워크 장애, 인증 실패, 데이터 변환 실패를 구분하고 서비스 전용 예외로 변환해야 합니다. 현재 구현은 `PLAN.md`의 “외부 API 오류 구분” 완료 기준을 만족하지 못합니다.

### 2.2. [높음] 성공과 실패의 응답 형식이 다름

성공 응답은 다음 구조입니다.

```json
{
  "success": true,
  "message": "...",
  "data": {}
}
```

반면 `HTTPException`과 422 검증 오류는 다음 구조입니다.

```json
{
  "detail": "..."
}
```

`app/routers/product_router.py:31`의 예외를 포함해 전역 예외 핸들러를 두고 실패 응답도 `ApiResponse` 형식으로 통일하는 것이 좋습니다.

### 2.3. [중간] 공통 응답의 `data: Any`가 타입 검증을 약화함

`app/core/api_response.py:13`의 `Any` 때문에 엔드포인트별 반환 데이터 계약과 OpenAPI 문서가 느슨해집니다.

`ApiResponse[T]` 제네릭 모델로 만들고 다음처럼 반환 데이터 타입을 명시하는 편이 좋습니다.

```python
ApiResponse[ProductPublic]
ApiResponse[list[ProductPublic]]
ApiResponse[ChatResponse]
```

### 2.4. [중간] Gemini 응답 타입이 보장되지 않음

`app/services/chat_service.py:18`의 `response.text`는 비어 있거나 `None`일 가능성이 있지만 `ChatResponse.answer`는 비어 있지 않은 `str`을 요구합니다. 응답 존재 여부를 검사한 후 명시적인 예외를 발생시켜야 합니다.

### 2.5. [중간] 애플리케이션 검증과 DB 제약이 다름

- Pydantic: `price >= 1` (`app/schemas/product_schema.py:8`)
- SQL: `price >= 0` (`sql/schema.sql:7`)

가격이 0인 데이터가 DB에는 들어갈 수 있지만 API에서는 거부됩니다. 두 계층의 제약 조건을 동일하게 맞춰야 합니다.

또한 서비스는 시간대가 포함된 `created_at` 값을 만들지만 DB 컬럼은 `TIMESTAMP`이므로 시간대가 손실될 수 있습니다. `TIMESTAMPTZ` 사용을 권장합니다.

### 2.6. [중간] 테스트가 예외 흐름을 충분히 다루지 않음

현재 테스트는 라우터의 정상 흐름 중심이며 다음 항목이 빠져 있습니다.

- Gemini API 키 누락 및 호출 실패
- Supabase 생성·조회·수정·삭제 실패
- 상품 생성 실패 시 500 응답
- 수정·삭제 대상이 없을 때의 응답
- 빈 이름, 공백 이름, 0 또는 음수 가격
- 외부 응답 데이터가 스키마와 다른 경우
- 공통 오류 응답 형식

## 3. 평가 기준별 점수

| 평가 기준 | 점수 | 평가 |
|---|---:|---|
| 코드의 일관성 | 12/15 | 계층 분리는 좋지만 포맷, import 순서와 구현 스타일이 파일마다 다름 |
| Argument & return 타입의 일관성 | 12/20 | 서비스 타입 힌트는 양호하나 `ApiResponse.data: Any`가 API 계약을 약화함 |
| 예외 처리 | 6/20 | 404 일부만 처리하며 외부 API·DB·검증 오류가 통일되지 않음 |
| 공통 모듈 사용 및 추가 사항 | 12/15 | 응답과 Supabase 연결을 공통화했으나 오류 처리·환경설정 공통화 필요 |
| 명명 규칙 | 13/15 | 전반적으로 snake_case를 준수하나 일부 함수명이 지나치게 일반적임 |
| 주석문 | 13/15 | 설명은 충분하지만 오래되거나 코드 내용을 반복하는 주석이 있음 |
| **합계** | **68/100** | **기본 구조는 양호하지만 운영 안정성 보강 필요** |

## 4. 기준별 상세 평가

### 4.1. 코드의 일관성

`product_service.py`는 비교적 표준적인 포맷이지만 `app/services/chat_service.py:6`은 매개변수와 연산자 주위 공백이 PEP 8과 다릅니다.

```python
def call_gemini(chat_request:ChatRequest)->ChatResponse:
```

다음과 같이 통일하는 것이 좋습니다.

```python
def call_gemini(chat_request: ChatRequest) -> ChatResponse:
```

자동 포맷 및 정적 검사를 위해 `ruff` 또는 `black` 설정을 추가하는 것도 권장합니다. 현재 프로젝트 가상환경에는 Ruff가 설치되어 있지 않아 린트 검증은 실행하지 못했습니다.

### 4.2. Argument & return 타입의 일관성

서비스 함수의 반환 타입은 전반적으로 잘 선언되어 있습니다. 다만 라우터의 `ApiResponse`가 실제 데이터 타입을 표현하지 못하고, 테스트의 가짜 함수 인자에도 타입이 없습니다.

`ProductUpdate`가 모든 필드를 필수로 받는 것은 `PUT` 의미에는 적합합니다. 부분 수정이 목적이라면 `PATCH` 엔드포인트와 선택적 필드를 가진 별도 스키마를 도입해야 합니다.

### 4.3. 예외 처리

현재 가장 취약한 평가 항목입니다. 다음과 같은 처리 구조를 권장합니다.

```text
외부 SDK 예외
  → 서비스 전용 예외로 변환
  → 전역 exception handler에서 처리
  → 일관된 ApiResponse 실패 응답 반환
```

Supabase 환경변수는 `get_supabase()`에서 검증하지만 Gemini API 키는 동일한 수준으로 검증하지 않아 설정 처리도 일관되지 않습니다.

### 4.4. 공통 모듈 사용 및 추가 사항

잘된 부분은 다음과 같습니다.

- Supabase 클라이언트 생성 공통화
- API 응답 모델 공통화
- Pydantic 스키마 분리

추가를 권장하는 공통 기능은 다음과 같습니다.

- 공통 설정 모듈 또는 Pydantic `BaseSettings`
- 서비스 전용 예외 클래스
- 전역 예외 핸들러
- 제네릭 응답 모델
- 공통 로깅 설정

`app/main.py:4`의 `import app.core.chat_config`는 import 부작용을 이용해 `.env`를 로딩합니다. 설정 객체를 명시적으로 생성하고 주입하는 편이 코드의 의도를 더 분명하게 표현합니다.

### 4.5. 명명 규칙

대부분 Python의 `snake_case` 규칙을 준수합니다. 다만 `app/routers/product_router.py`의 `get`, `delete`, `update`, `create`는 의미가 지나치게 넓습니다.

다음과 같이 엔드포인트 대상을 이름에 포함하는 것을 권장합니다.

- `create_product`
- `get_product`
- `delete_product`
- `update_product`

`/product/getall` 역시 `/products` 같은 REST 스타일 경로로 변경하면 API 경로의 일관성이 좋아집니다.

### 4.6. 주석문

서비스의 `# 1. 입력`, `# 2. 전체조회` 같은 주석은 코드 자체가 이미 설명하는 내용을 반복합니다. 반대로 예외 처리 정책이나 외부 API 제약처럼 중요한 설명은 부족합니다.

`app/core/supabase_client.py:16`에는 현재 프로젝트와 무관한 과거 디렉터리 설명이 남아 있고, 오류 메시지에도 `C:\aidev\02_supabase-ai-backend\.env` 하드코딩 경로가 들어 있습니다. 현재 실제 경로와 다르므로 제거하거나 `ENV_PATH` 값을 이용해야 합니다.

## 5. 검증 결과

| 검증 항목 | 결과 |
|---|---|
| pytest | 7개 테스트 통과 |
| Python 컴파일 검사 | 통과 |
| Ruff 정적 검사 | 프로젝트 가상환경에 미설치되어 실행하지 못함 |

테스트 실행 중 다음 의존성 경고도 확인되었습니다.

- Starlette `TestClient`의 httpx 관련 deprecation 경고
- 기존 `gotrue` 패키지 대신 `supabase_auth` 사용을 권고하는 경고

## 6. 개선 우선순위

1. Gemini 및 Supabase 예외 처리 추가
2. 성공·실패 공통 응답 형식 통일
3. `ApiResponse[T]` 제네릭 타입 적용
4. DB 제약과 Pydantic 검증 조건 통일
5. 실패·경계값 테스트 보강
6. 포맷터·린터 도입 및 명명·주석 정리

