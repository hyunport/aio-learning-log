# FastAPI Gemini·Supabase 프로젝트 단계별 개발 계획서

## 1. 계획서 개요

이 문서는 `pre_plan.md`에서 정의한 요구사항과 설계를 실제 개발 작업으로 변환한 3일 실행 계획서다. 팀원 5명이 동시에 작업하더라도 코드 충돌과 책임 중복을 줄일 수 있도록 담당 영역, 작업 순서, 산출물, 검증 기준, 통합 시점을 구체적으로 정의한다.

### 확정 조건

| 항목 | 확정 내용 |
|---|---|
| 개발 언어 | Python 3.12.7 |
| 웹 프레임워크 | FastAPI |
| 데이터베이스 | Supabase의 PostgreSQL |
| 외부 AI | Google Gemini API |
| 배포 플랫폼 | Render Web Service |
| 개발 인원 | 5명 |
| 개발 기간 | 3일 |
| 데이터 접근 방식 | 백엔드에서 Supabase Python Client 사용 |
| 테스트 | pytest + FastAPI TestClient |

### 최종 목표

3일차 종료 시 다음 결과가 모두 준비되어야 한다.

1. Gemini 채팅 API가 정상 동작한다.
2. Supabase PostgreSQL 기반 상품 CRUD가 정상 동작한다.
3. 성공과 실패 응답 형식이 일관된다.
4. 핵심 정상·실패·경계값 테스트가 통과한다.
5. Render에 Python 3.12.7 기반 Web Service가 배포된다.
6. `/health`, `/docs`, 채팅 API, 상품 CRUD를 배포 URL에서 확인한다.
7. 실제 비밀키가 Git 저장소에 포함되지 않는다.

---

## 2. 3일 개발 운영 원칙

개발 기간이 짧기 때문에 기능의 수보다 통합 가능한 상태를 유지하는 것이 중요하다.

### 2.1. 우선순위

| 우선순위 | 범위 | 설명 |
|---:|---|---|
| P0 | 필수 | 앱 실행, DB 스키마, 상품 CRUD, Gemini 호출, 환경변수, 기본 테스트, Render 배포 |
| P1 | 중요 | 공통 응답, 전역 예외 처리, RLS, 헬스체크, 실패 테스트, 문서화 |
| P2 | 여유 시 | 페이지네이션, 요청 ID, 고급 로깅, 추가 리팩터링 |

P0 또는 P1 작업이 남아 있으면 P2 작업을 시작하지 않는다.

### 2.2. 브랜치와 병합 원칙

- 기본 브랜치: `main`
- 개발 통합 브랜치: `develop`
- 개인 작업 브랜치: `feature/<업무명>`
- 긴급 수정 브랜치: `fix/<문제명>`
- `main`에는 직접 push하지 않는다.
- 모든 변경은 Pull Request와 최소 1명의 리뷰를 거친다.
- 하나의 PR은 가능한 한 하나의 책임만 포함한다.
- DB 스키마, 공통 응답, 공통 설정처럼 다른 작업에 영향을 주는 변경은 우선 병합한다.
- 병합 전에 최소한 `pytest -q`와 문법 검사를 실행한다.

### 2.3. 통합 시점

매일 최소 두 번 통합한다.

| 시점 | 목적 |
|---|---|
| 12:00 | 오전 작업 병합, 인터페이스 충돌 조기 발견 |
| 17:00 | 당일 기능 통합, 전체 테스트 및 다음 날 준비 |

3일차에는 15:00 이후 신규 기능 개발을 중단하고 배포와 결함 수정에 집중한다.

---

## 3. 팀 구성과 역할

실제 이름이 정해지면 팀원 A~E를 팀원 이름으로 교체한다. 각 팀원은 주 담당과 교차 리뷰 담당을 가진다.

| 팀원 | 주 역할 | 담당 범위 | 교차 리뷰 대상 |
|---|---|---|---|
| 팀원 A | 팀 리더·아키텍처·통합 | 일정, 인터페이스 확정, 공통 설정, 앱 구성, 통합, Render 배포 | 전체 PR 최종 확인 |
| 팀원 B | DB·상품 서비스 | Supabase 프로젝트, SQL, RLS, 상품 CRUD 서비스 | 팀원 D의 상품 테스트 |
| 팀원 C | Gemini·채팅 | 채팅 스키마, Gemini 서비스, 채팅 라우터, 외부 API 예외 | 팀원 E의 채팅 테스트 |
| 팀원 D | API·공통 모듈 | 상품 스키마·라우터, 공통 응답, 공통 예외·핸들러 | 팀원 B의 상품 서비스 |
| 팀원 E | QA·문서·배포 지원 | 테스트 기반, 전체 테스트, README, 배포 체크리스트 | 팀원 C의 채팅 기능 |

### 3.1. 공통 책임

모든 팀원은 다음을 수행한다.

- 자신이 작성한 코드에 타입 힌트를 추가한다.
- 공개 함수에 역할을 설명하는 docstring을 작성한다.
- 정상 경로뿐 아니라 실패 경로도 최소 한 개 이상 테스트한다.
- 비밀키를 코드, 주석, 캡처, 채팅, 커밋에 올리지 않는다.
- PR 설명에 변경 내용, 테스트 결과, 영향을 받는 파일을 기록한다.
- 다른 팀원이 사용할 인터페이스를 바꿀 때 먼저 팀에 알린다.

### 3.2. 의사결정 권한

- API 경로와 응답 형식 변경: 팀원 A + 관련 담당자 합의
- DB 컬럼과 제약 변경: 팀원 A + B + D 합의
- 배포 설정 변경: 팀원 A + E 합의
- 비밀키 노출 발견: 발견자가 즉시 공유하고 키 관리자가 폐기·재발급
- 일정 지연 시 범위 축소: 팀원 A가 P2부터 제거하고 팀에 기록

---

## 4. 목표 아키텍처와 파일 책임

```text
클라이언트
  → Render Web Service
  → FastAPI Router
  → Pydantic 검증
  → Service
  ├─→ Google Gemini API
  └─→ Supabase Data API → PostgreSQL
```

### 권장 파일 구조

```text
app/
├── main.py
├── core/
│   ├── config.py
│   ├── api_response.py
│   ├── exceptions.py
│   ├── exception_handlers.py
│   └── supabase_client.py
├── routers/
│   ├── chat_router.py
│   └── product_router.py
├── schemas/
│   ├── chat_schema.py
│   └── product_schema.py
└── services/
    ├── chat_service.py
    └── product_service.py
sql/
└── schema.sql
tests/
├── conftest.py
├── test_chat_router.py
├── test_chat_service.py
├── test_product_router.py
└── test_product_service.py
.python-version
.env.example
render.yaml
requirements.txt
README.md
pre_plan.md
dev_plan.md
```

### 계층 간 규칙

- 라우터는 Supabase나 Gemini SDK를 직접 호출하지 않는다.
- 서비스는 `HTTPException`을 직접 만들지 않는다.
- 스키마는 외부 호출을 하지 않는다.
- 환경변수 읽기는 `core/config.py`로 모은다.
- 외부 SDK의 원시 응답은 서비스에서 Pydantic 모델로 변환한다.
- 공통 예외 핸들러가 프로젝트 예외를 HTTP 응답으로 변환한다.

---

## 5. 개발 전 확정할 인터페이스

오전 1시간 안에 아래 계약을 확정하고 이후에는 합의 없이 변경하지 않는다.

### 5.1. API 경로

| 기능 | 메서드 | 권장 경로 | 성공 코드 |
|---|---|---|---:|
| 헬스체크 | GET | `/health` | 200 |
| Gemini 채팅 | POST | `/chat/gemini` | 200 |
| 상품 생성 | POST | `/products` | 201 |
| 상품 목록 | GET | `/products` | 200 |
| 상품 단건 | GET | `/products/{product_id}` | 200 |
| 상품 수정 | PUT | `/products/{product_id}` | 200 |
| 상품 삭제 | DELETE | `/products/{product_id}` | 200 |

기존 `/product/create`, `/product/getall` 등의 경로를 유지해야 한다면 1일차 킥오프에서 결정한다. 3일 일정에서는 기존 경로와 신규 경로를 동시에 유지하는 호환성 작업을 기본 범위에 넣지 않는다.

### 5.2. 공통 응답

```json
{
  "success": true,
  "message": "처리 결과 메시지",
  "data": {}
}
```

실패 응답도 동일한 필드를 사용한다.

```json
{
  "success": false,
  "message": "오류 메시지",
  "data": null
}
```

### 5.3. 서비스 반환 규칙

| 서비스 | 정상 반환 | 데이터 없음 | 외부 실패 |
|---|---|---|---|
| `create_product` | `ProductPublic` | 해당 없음 | `ExternalServiceError` |
| `get_product` | `ProductPublic` | `None` | `ExternalServiceError` |
| `get_products` | `list[ProductPublic]` | `[]` | `ExternalServiceError` |
| `update_product` | `ProductPublic` | `None` | `ExternalServiceError` |
| `delete_product` | `ProductPublic` | `None` | `ExternalServiceError` |
| `call_gemini` | `ChatResponse` | 해당 없음 | 설정·외부·응답 예외 |

---

## 6. Python 3.12.7 환경 구현

### 6.1. 버전 고정

프로젝트 루트에 `.python-version` 파일을 추가한다.

```text
3.12.7
```

Render는 현재 Python 버전을 `PYTHON_VERSION` 환경변수 또는 `.python-version`으로 지정할 수 있으므로 두 환경의 버전을 일치시킨다. Render 기본 버전은 시간이 지나며 변경될 수 있기 때문에 명시적으로 고정한다.

### 6.2. 로컬 가상환경

Windows 기준:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
```

확인 결과가 반드시 다음과 같아야 한다.

```text
Python 3.12.7
```

### 6.3. 의존성 관리

필수 패키지 범위:

- `fastapi`
- `uvicorn`
- `pydantic`
- `pydantic-settings` 또는 `python-dotenv`
- `google-genai`
- `supabase`
- `pytest`
- `httpx` 또는 현재 TestClient와 호환되는 테스트 의존성
- `ruff`

작업 절차:

1. 현재 코드에서 실제 import되는 직접 의존성을 확인한다.
2. 불필요한 전이 의존성을 `requirements.txt`에 직접 나열하지 않는다.
3. 로컬에서 새 가상환경을 만든 뒤 설치 가능 여부를 확인한다.
4. Python 3.12.7에서 import와 테스트가 통과하는지 확인한다.
5. 최종 버전 고정 방식은 팀이 합의해 일관되게 사용한다.

---

## 7. Supabase PostgreSQL 구현 계획

### 7.1. 프로젝트 생성과 접근 정보

담당: 팀원 B, 검토: 팀원 A

1. 팀 공용 Supabase 조직 또는 프로젝트를 생성한다.
2. 리전은 주 사용자와 Render 서비스의 지연 시간을 고려해 선택한다.
3. 백엔드 연결에 필요한 Project URL과 서버 전용 Secret/Service Role 값을 확인한다.
4. 비밀값은 팀 비밀 관리 채널로만 전달한다.
5. `.env.example`에는 자리표시자만 남긴다.
6. 키가 노출된 적이 있다면 즉시 폐기·재발급한다.

Supabase 공식 문서에 따르면 service-role 또는 secret 키는 RLS를 우회할 수 있으므로 브라우저에 절대 노출하지 않고 서버 환경변수로만 사용한다.

### 7.2. SQL 적용

`pre_plan.md`의 SQL을 `sql/schema.sql`에 반영한다.

필수 구성:

- `public.products` 테이블
- `id TEXT PRIMARY KEY`
- `name VARCHAR(50) NOT NULL`
- 공백 이름 금지 CHECK
- `price INTEGER NOT NULL CHECK (price >= 1)`
- `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- 최신순 조회 인덱스
- RLS 활성화
- 샘플 상품 10건
- `ON CONFLICT` 기반 재실행 가능 INSERT

### 7.3. 권한 정책

이 프로젝트는 백엔드 전용 service-role 또는 secret 키로 Supabase Data API를 호출한다.

1. `public.products`에 RLS를 활성화한다.
2. `anon`, `authenticated`에 불필요한 직접 CRUD 정책을 만들지 않는다.
3. `service_role`에는 서버 CRUD에 필요한 권한을 확인한다.
4. 프론트엔드에는 publishable/anon 키조차 현재 범위에서는 제공하지 않는다.
5. 이후 사용자 인증을 추가할 때 사용자별 RLS 정책을 별도 설계한다.

Supabase는 SQL Editor로 만든 공개 스키마 테이블에 RLS를 명시적으로 켜도록 안내하며, Data API 보안은 GRANT와 RLS 두 계층을 함께 고려해야 한다.

### 7.4. DB 검증 SQL

```sql
SELECT id, name, price, created_at
FROM public.products
ORDER BY created_at DESC, id DESC;
```

제약 검증은 트랜잭션 안에서 실행하고 롤백한다.

```sql
BEGIN;

INSERT INTO public.products (id, name, price)
VALUES ('invalid-name', '   ', 1000);

ROLLBACK;
```

```sql
BEGIN;

INSERT INTO public.products (id, name, price)
VALUES ('invalid-price', '검증 상품', 0);

ROLLBACK;
```

두 INSERT는 CHECK 제약으로 실패해야 한다.

### 7.5. DB 완료 기준

- [ ] 테이블 생성 성공
- [ ] 샘플 데이터 10건 확인
- [ ] 상품명 공백 데이터 거부
- [ ] 가격 0 데이터 거부
- [ ] `created_at` 시간대 확인
- [ ] 최신순 인덱스 확인
- [ ] RLS 활성화 확인
- [ ] 익명 Data API 직접 접근 차단 확인
- [ ] 백엔드 키를 사용한 CRUD 성공

---

## 8. 공통 설정 구현 계획

담당: 팀원 A

### 8.1. 설정 모델

`app/core/config.py`에서 다음 값을 관리한다.

| 설정 | 필수 | 기본값 | 비밀 여부 |
|---|---:|---|---:|
| `PYTHON_VERSION` | 아니오 | `3.12.7` | 아니오 |
| `GEMINI_API_KEY` | 예 | 없음 | 예 |
| `GEMINI_MODEL` | 예 | 팀 합의 모델 | 아니오 |
| `SUPABASE_URL` | 예 | 없음 | 부분적으로 민감 |
| `SUPABASE_SERVICE_ROLE_KEY` 또는 secret 키 | 예 | 없음 | 예 |
| `APP_ENV` | 아니오 | `development` | 아니오 |

### 8.2. 구현 규칙

- 환경변수는 애플리케이션 시작 시 검증한다.
- 필수값 누락을 실제 API 요청 시점까지 미루지 않는다.
- 설정 오류 메시지에 실제 값이나 로컬 절대경로를 포함하지 않는다.
- `.env`는 로컬 개발에서만 사용한다.
- Render에서는 Dashboard 또는 `render.yaml`의 secret 환경변수를 사용한다.
- 테스트에서는 환경변수를 monkeypatch하거나 테스트 설정 객체를 주입한다.

### 8.3. 완료 기준

- [ ] 정상 설정으로 앱 import 성공
- [ ] Gemini 키 누락 시 명확한 오류
- [ ] Supabase 설정 누락 시 명확한 오류
- [ ] 설정 값이 로그와 API 응답에 노출되지 않음
- [ ] 테스트에서 실제 `.env` 없이 설정 대체 가능

---

## 9. 공통 응답과 예외 처리 구현

담당: 팀원 D, 통합: 팀원 A

### 9.1. 공통 응답

`ApiResponse[T]` 제네릭 모델을 구현한다.

```python
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: T | None = None
```

### 9.2. 프로젝트 예외

`app/core/exceptions.py`에 다음 예외를 정의한다.

- `AppError`: 프로젝트 예외의 부모
- `ConfigurationError`: 필수 설정 누락·오류
- `ExternalServiceError`: Gemini·Supabase 호출 실패
- `ExternalResponseError`: 외부 응답 형식 또는 내용 오류
- `ProductNotFoundError`: 상품 없음

각 예외는 사용자 메시지와 내부 오류 원인을 분리할 수 있어야 한다.

### 9.3. 예외 매핑

| 예외 | HTTP 상태 | 사용자 메시지 예시 |
|---|---:|---|
| 요청 검증 오류 | 422 | 입력값을 확인해 주세요. |
| `ProductNotFoundError` | 404 | 상품을 찾을 수 없습니다. |
| `ConfigurationError` | 503 | 서버 설정을 확인하고 있습니다. |
| `ExternalServiceError` | 502 | 외부 서비스 처리에 실패했습니다. |
| `ExternalResponseError` | 502 | 외부 서비스 응답을 처리하지 못했습니다. |
| 예상하지 못한 예외 | 500 | 서버 처리 중 오류가 발생했습니다. |

### 9.4. 완료 기준

- [ ] 정상 응답이 제네릭 데이터 타입을 표현함
- [ ] 404, 422, 500, 502, 503 응답 구조가 동일함
- [ ] SDK 오류 원문이 사용자에게 노출되지 않음
- [ ] OpenAPI 문서에 반환 모델이 표시됨
- [ ] 예외 핸들러별 자동 테스트 존재

---

## 10. 상품 기능 단계별 구현

주 서비스 담당: 팀원 B  
스키마·라우터 담당: 팀원 D

### 10.1. 상품 스키마

1. `ProductCreate`를 작성한다.
2. `ProductUpdate`를 작성한다.
3. `ProductPublic`을 작성한다.
4. 상품명 앞뒤 공백 제거 규칙을 적용한다.
5. 상품명 1~50자와 가격 1 이상을 검증한다.
6. Swagger 예시를 추가한다.

### 10.2. Supabase Client

1. 설정 모듈에서 URL과 서버 전용 키를 받는다.
2. `create_client()`로 Client를 생성한다.
3. 모든 상품 서비스가 같은 생성 함수를 사용한다.
4. 테스트에서 `get_supabase()`를 가짜 객체로 교체할 수 있게 한다.

### 10.3. 생성 서비스

1. 검증된 `ProductCreate`를 받는다.
2. 상품 ID를 생성한다.
3. 서울 시간대가 포함된 생성 시각을 만든다.
4. `products` 테이블에 INSERT한다.
5. 반환 행이 존재하는지 검사한다.
6. `ProductPublic.model_validate()`로 결과를 검증한다.
7. SDK 오류를 공통 외부 서비스 예외로 변환한다.

가능하면 시간 기반 문자열 대신 UUID 도입을 검토한다. 기존 스키마와 테스트 호환이 우선이라면 현재 TEXT ID 방식을 유지한다.

### 10.4. 단건 조회 서비스

1. `id = product_id` 조건으로 조회한다.
2. 결과가 없으면 `None`을 반환한다.
3. 여러 건이 오더라도 첫 행만 암묵적으로 사용하지 말고 PK 조건을 신뢰할 수 있는지 확인한다.
4. 결과 행을 `ProductPublic`으로 검증한다.

### 10.5. 목록 조회 서비스

1. 모든 상품을 조회한다.
2. `created_at DESC`, `id DESC` 순으로 정렬한다.
3. 결과가 없으면 빈 목록을 반환한다.
4. 각 행을 `ProductPublic`으로 변환한다.

### 10.6. 수정 서비스

1. 상품 ID와 `ProductUpdate`를 받는다.
2. 이름과 가격을 UPDATE한다.
3. 반환 행이 없으면 `None`을 반환한다.
4. 수정된 행을 `ProductPublic`으로 검증한다.

### 10.7. 삭제 서비스

1. 상품 ID 조건으로 DELETE한다.
2. 반환 행이 없으면 `None`을 반환한다.
3. 삭제된 행을 `ProductPublic`으로 검증한다.

### 10.8. 상품 라우터

- 생성: `POST /products`, `201`
- 목록: `GET /products`, `200`
- 단건: `GET /products/{product_id}`, `200` 또는 `404`
- 수정: `PUT /products/{product_id}`, `200` 또는 `404`
- 삭제: `DELETE /products/{product_id}`, `200` 또는 `404`

라우터는 요청·응답과 상태 코드만 책임지고 쿼리를 작성하지 않는다.

### 10.9. 상품 완료 기준

- [ ] 5개 CRUD 엔드포인트 정상
- [ ] 없는 상품 조회·수정·삭제 404
- [ ] 빈 목록은 200과 `[]`
- [ ] 공백 이름과 잘못된 가격 422
- [ ] DB 실패 502
- [ ] 응답 데이터가 `ProductPublic`과 일치
- [ ] 목록 정렬 순서 테스트 통과

---

## 11. Gemini 채팅 단계별 구현

담당: 팀원 C

### 11.1. 채팅 스키마

1. `ChatRequest.user_id`를 1~100자로 제한한다.
2. `ChatRequest.prompt`를 1~4,000자로 제한한다.
3. 두 문자열의 앞뒤 공백을 제거한다.
4. 공백만 있는 입력을 거부한다.
5. `ChatResponse.answer`는 비어 있지 않은 문자열로 제한한다.

### 11.2. Gemini 서비스

1. 설정 객체에서 API 키와 모델명을 받는다.
2. GenAI Client를 생성한다.
3. `prompt`를 모델에 전달한다.
4. SDK 예외를 `ExternalServiceError`로 변환한다.
5. `response.text`가 `None`인지 확인한다.
6. 앞뒤 공백 제거 후 빈 문자열인지 확인한다.
7. 정상 답변을 `ChatResponse`로 반환한다.

### 11.3. 채팅 라우터

1. `POST /chat/gemini`를 등록한다.
2. 요청 본문을 `ChatRequest`로 받는다.
3. 서비스가 반환한 `ChatResponse`를 공통 응답에 담는다.
4. 응답 타입을 `ApiResponse[ChatResponse]`로 선언한다.
5. 내부 예외는 전역 핸들러에 맡긴다.

### 11.4. 채팅 완료 기준

- [ ] 정상 질문 200
- [ ] 빈 질문 422
- [ ] 공백 질문 422
- [ ] 최대 길이 초과 422
- [ ] API 키 누락 503
- [ ] Gemini 호출 실패 502
- [ ] Gemini 빈 응답 502
- [ ] 실제 Gemini 연동 1회 이상 수동 확인

---

## 12. 테스트 구현 계획

총괄: 팀원 E  
기능별 테스트 보조: 각 기능 담당자

### 12.1. 테스트 원칙

- 자동 테스트는 실제 Gemini와 Supabase에 연결하지 않는다.
- 외부 호출은 monkeypatch 또는 mock으로 대체한다.
- 테스트끼리 실행 순서에 의존하지 않는다.
- 하나의 테스트는 하나의 핵심 동작을 검증한다.
- 상태 코드뿐 아니라 JSON 구조와 데이터도 확인한다.
- 테스트 데이터에 실제 키나 운영 URL을 사용하지 않는다.

### 12.2. 공통 fixture

`tests/conftest.py`에 다음을 준비한다.

- FastAPI `TestClient`
- 샘플 `ProductPublic`
- 가짜 Supabase 응답 객체
- 테스트용 설정
- 환경변수 monkeypatch

### 12.3. 필수 테스트 목록

#### 공통

- [ ] `/health`가 200 반환
- [ ] 공통 성공 응답 구조
- [ ] 공통 실패 응답 구조
- [ ] 422 오류 구조
- [ ] 예상하지 못한 오류 500 구조

#### 상품

- [ ] 생성 성공
- [ ] 빈 상품명
- [ ] 공백 상품명
- [ ] 상품명 50자와 51자 경계
- [ ] 가격 1, 0, 음수 경계
- [ ] 단건 조회 성공
- [ ] 단건 조회 없음
- [ ] 목록 여러 건과 정렬
- [ ] 빈 목록
- [ ] 수정 성공과 없음
- [ ] 삭제 성공과 없음
- [ ] Supabase 호출 실패
- [ ] 잘못된 DB 응답 검증 실패

#### 채팅

- [ ] 정상 답변
- [ ] 빈 사용자 ID
- [ ] 빈 질문
- [ ] 공백 질문
- [ ] 질문 최대 길이 경계
- [ ] API 키 누락
- [ ] Gemini SDK 실패
- [ ] Gemini 응답 `None`
- [ ] Gemini 빈 문자열 응답

### 12.4. 품질 게이트

병합 전 실행:

```powershell
python -m compileall -q app tests
python -m pytest -q
python -m ruff check app tests
```

전체 포맷:

```powershell
python -m ruff format app tests
```

포맷 명령은 파일을 변경하므로 담당자가 변경 내용을 확인한 뒤 커밋한다.

---

## 13. 헬스체크와 운영 준비

담당: 팀원 A, 테스트: 팀원 E

### 13.1. 헬스체크 엔드포인트

`GET /health`를 추가한다.

기본 응답:

```json
{
  "status": "ok"
}
```

단순 liveness 헬스체크는 Gemini를 호출하지 않는다. 외부 LLM 호출은 비용과 지연이 있고 일시 장애로 앱 자체가 재시작되는 문제를 만들 수 있다.

Render 공식 문서에 따르면 HTTP 헬스체크는 2xx 또는 3xx 응답을 정상으로 판단하며, 새 배포의 준비 상태와 실행 인스턴스의 상태 확인에 사용된다.

### 13.2. 준비 상태 정책

3일 프로젝트에서는 `/health`가 FastAPI 프로세스의 응답 가능 여부만 확인하도록 한다. Supabase 연결 확인이 필요하면 별도 `/ready` 엔드포인트를 추가하되 다음을 지킨다.

- 매우 가벼운 조회만 사용한다.
- Gemini는 호출하지 않는다.
- 키와 DB 상세 오류를 응답에 노출하지 않는다.
- 외부 장애 시 Render가 반복 재시작하는 운영 영향을 검토한다.

### 13.3. 로깅

- 앱 시작과 종료
- 요청 상태 코드
- 외부 서비스 실패 종류
- 배포 환경 구분
- 예외 stack trace는 서버 로그에만 기록
- API 키, service-role/secret 키, 질문 원문은 기록 금지

---

## 14. Render 배포 구현 계획

배포 총괄: 팀원 A  
배포 검증 및 문서: 팀원 E

Render 공식 FastAPI 가이드는 Python Web Service의 빌드 명령으로 `pip install -r requirements.txt`, 시작 명령으로 Uvicorn을 `0.0.0.0`과 Render의 `$PORT`에 바인딩하는 방식을 안내한다. 현재 프로젝트의 앱 경로에 맞춰 시작 모듈을 `app.main:app`으로 지정한다.

### 14.1. 배포 전 저장소 준비

필수 파일:

- `requirements.txt`
- `.python-version`
- `.env.example`
- `render.yaml`
- `app/main.py`
- `/health` 엔드포인트
- 최신 README

확인 사항:

- `app.main:app` import 성공
- `.env`가 Git에서 제외됨
- 실제 키가 Git 추적 파일에 없음
- Python 3.12.7에서 설치와 테스트 성공
- `uvicorn`이 직접 의존성에 포함됨

### 14.2. Render 서비스 설정

| 설정 | 값 |
|---|---|
| Service Type | Web Service |
| Runtime | Python |
| Branch | `main` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |
| Python Version | `3.12.7` |
| Auto Deploy | 3일차 최종 배포 전에는 선택적으로 비활성, 안정화 후 활성 |

Render Web Service는 외부 요청을 받기 위해 `0.0.0.0`에 바인딩해야 하며, `$PORT` 환경변수 사용이 권장된다.

### 14.3. render.yaml 초안

```yaml
services:
  - type: web
    name: mini-project-api
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /health
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.7
      - key: APP_ENV
        value: production
      - key: GEMINI_API_KEY
        sync: false
      - key: GEMINI_MODEL
        sync: false
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
```

`sync: false`로 선언한 값은 저장소에 값을 기록하지 않고 Render Dashboard에서 직접 입력한다. 실제 서비스 플랜과 리전은 배포 시 팀이 선택하며, 무료 플랜을 사용할 경우 제한과 초기 응답 지연 가능성을 배포 전에 확인한다.

### 14.4. 환경변수 등록

Render Dashboard에 다음을 등록한다.

- `PYTHON_VERSION=3.12.7`
- `APP_ENV=production`
- `GEMINI_API_KEY=<실제 값>`
- `GEMINI_MODEL=<확정 모델>`
- `SUPABASE_URL=<프로젝트 URL>`
- `SUPABASE_SERVICE_ROLE_KEY=<서버 전용 값>`

비밀값은 `render.yaml`, `.env.example`, README에 직접 작성하지 않는다.

### 14.5. 첫 배포 순서

1. `develop`의 검증된 변경을 `main`에 병합한다.
2. 태그 또는 배포 기준 커밋 SHA를 기록한다.
3. Render에서 Git 저장소와 `main` 브랜치를 연결한다.
4. Build/Start 명령과 `/health`를 설정한다.
5. Python 3.12.7과 비밀 환경변수를 입력한다.
6. 첫 배포를 시작한다.
7. Build 로그에서 Python 버전과 패키지 설치를 확인한다.
8. Runtime 로그에서 Uvicorn 시작과 포트 바인딩을 확인한다.
9. `/health`가 200인지 확인한다.
10. `/docs`가 열리는지 확인한다.
11. 상품 조회 → 생성 → 수정 → 삭제를 순서대로 확인한다.
12. Gemini 채팅을 한 번 호출한다.
13. 로그에 비밀값이 없는지 확인한다.

### 14.6. 배포 실패 대응

| 증상 | 우선 확인 |
|---|---|
| Build 실패 | Python 3.12.7 지원, requirements 충돌, 패키지명 |
| 앱 import 실패 | `app.main:app`, 패키지 경로, 환경변수 로드 시점 |
| 502 Bad Gateway | `0.0.0.0` 바인딩, `$PORT`, 프로세스 종료 로그 |
| 헬스체크 실패 | `/health` 존재, 2xx 응답, 외부 서비스 의존 여부 |
| Supabase 401/403 | 서버 키 종류, 환경변수 공백, RLS와 Authorization 헤더 |
| Gemini 인증 실패 | API 키 재확인, 모델명, 키 권한 |
| 데이터 검증 실패 | DB 컬럼 타입, `TIMESTAMPTZ`, 샘플 데이터 형식 |

### 14.7. 배포 완료 기준

- [ ] Render 빌드 성공
- [ ] Python 3.12.7 사용 확인
- [ ] `0.0.0.0:$PORT` 바인딩 확인
- [ ] `/health` 200
- [ ] `/docs` 접근 가능
- [ ] 배포 URL에서 상품 CRUD 성공
- [ ] 배포 URL에서 Gemini 응답 성공
- [ ] Render 로그에 비밀값 없음
- [ ] 배포 커밋 SHA와 URL 기록
- [ ] 장애 시 이전 안정 배포로 되돌릴 기준 확보

---

## 15. 3일 상세 일정

아래 일정은 하루 09:00~18:00, 점심 1시간을 기준으로 한다. 팀 상황에 따라 시간은 조정할 수 있지만 통합 시점은 유지한다.

## Day 1 — 기반 확정, DB, 공통 계약, 기능 골격

### 09:00~10:00: 킥오프와 계약 확정 — 전원

공통 작업:

1. `pre_plan.md`와 `dev_plan.md`를 함께 확인한다.
2. API 경로를 기존 방식과 REST 방식 중 하나로 확정한다.
3. 공통 응답 JSON과 상태 코드를 확정한다.
4. DB 컬럼과 타입을 확정한다.
5. 팀원 실명과 역할을 기록한다.
6. 브랜치와 PR 규칙을 확정한다.
7. 실제 키 노출 여부를 확인하고 필요하면 즉시 폐기·재발급한다.

산출물:

- 확정된 API 표
- 담당자 표
- `develop` 및 개인 브랜치
- 보안 조치 기록

### 10:00~12:00: 병렬 개발 1

#### 팀원 A

- Python 3.12.7 환경 확인
- `.python-version` 작성
- `core/config.py` 설계 및 구현
- `main.py` 앱 팩토리 또는 앱 구성 정리
- `/health` 골격 추가

#### 팀원 B

- Supabase 프로젝트와 접근 권한 확인
- `sql/schema.sql` 작성
- 테이블, CHECK, 인덱스, RLS 적용
- 샘플 데이터 입력 및 검증

#### 팀원 C

- `ChatRequest`, `ChatResponse` 구현
- Gemini 서비스 인터페이스 구현
- Gemini SDK mock 가능 구조 작성

#### 팀원 D

- `ProductCreate`, `ProductUpdate`, `ProductPublic` 구현
- `ApiResponse[T]` 구현
- 프로젝트 예외 클래스 초안 작성

#### 팀원 E

- `tests/conftest.py` 골격
- TestClient와 공통 fixture 준비
- 테스트 목록을 실제 테스트 함수 이름으로 작성
- README 환경설정 초안 작성

### 12:00 통합 1

- 설정, 스키마, 응답 모델, 예외 인터페이스를 우선 병합한다.
- import 오류와 타입 이름 충돌을 해결한다.
- 전원이 최신 `develop`을 반영한다.

통합 게이트:

```powershell
python -m compileall -q app tests
python -m pytest -q
```

### 13:00~15:00: 병렬 개발 2

#### 팀원 A

- 전역 예외 핸들러와 앱 등록
- 환경별 설정 테스트
- Render 배포 요구사항 점검

#### 팀원 B

- Supabase Client 공통 모듈
- 상품 생성·단건 조회 서비스
- DB 응답 모델 변환

#### 팀원 C

- Gemini 호출 구현
- 키 누락, SDK 오류, 빈 응답 처리
- 채팅 라우터 구현

#### 팀원 D

- 상품 생성·단건 조회 라우터
- 201, 404 응답 처리
- Swagger response model 연결

#### 팀원 E

- 채팅 라우터 정상·422 테스트
- 상품 스키마 경계값 테스트
- 공통 응답 테스트

### 15:00~17:00: 병렬 개발 3

#### 팀원 B + D

- 생성·단건 조회 서비스와 라우터 연결
- 실제 Supabase 수동 확인
- 인터페이스 불일치 수정

#### 팀원 C + E

- 채팅 mock 테스트 완성
- 실제 Gemini 1회 수동 확인
- 오류 응답 검증

#### 팀원 A

- 병합 충돌 지원
- 예외 처리 통합
- 로그에서 비밀값 노출 여부 확인

### 17:00~18:00: Day 1 통합과 회고

필수 결과:

- [ ] Python 3.12.7 로컬 환경
- [ ] DB 테이블과 샘플 데이터
- [ ] 공통 설정·응답·예외 골격
- [ ] 채팅 정상 흐름
- [ ] 상품 생성·단건 조회 골격
- [ ] 기본 테스트 통과

미완료 작업은 담당자와 완료 시간을 Day 2 보드에 명시한다.

---

## Day 2 — CRUD 완성, 실패 처리, 테스트 확대, 배포 사전 준비

### 09:00~09:30: 상태 점검 — 전원

- Day 1 미완료 항목 확인
- 인터페이스 변경 여부 공유
- P0 차단 문제 우선 배정

### 09:30~12:00: 병렬 개발 1

#### 팀원 A

- 예외 핸들러 완성
- 422 오류 공통 응답 적용
- 로깅 설정
- `/health` 테스트 가능 상태 완성

#### 팀원 B

- 상품 목록·수정·삭제 서비스
- 목록 최신순 정렬
- SDK 오류 변환

#### 팀원 C

- 채팅 서비스 실패 흐름 완성
- 설정 객체 주입 또는 mock 구조 정리
- 타입과 docstring 검토

#### 팀원 D

- 상품 목록·수정·삭제 라우터
- 404와 공통 응답 연결
- OpenAPI 응답 모델 정리

#### 팀원 E

- 상품 CRUD 라우터 테스트
- 채팅 실패 테스트
- 테스트 누락표 갱신

### 12:00 통합 2

전체 상품 CRUD와 채팅을 `develop`에서 연결한다.

검증:

```powershell
python -m compileall -q app tests
python -m pytest -q
python -m ruff check app tests
```

### 13:00~15:00: 통합 테스트와 결함 수정

#### 팀원 A + E

- 전체 테스트 실행
- 실패 원인 분류
- Render용 시작 명령 로컬 검증

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### 팀원 B + D

- 실제 Supabase CRUD 수동 테스트
- DB 제약과 Pydantic 검증 불일치 수정
- RLS와 권한 확인

#### 팀원 C

- 실제 Gemini 수동 테스트
- 타임아웃·빈 응답·인증 실패 확인
- 사용자 오류 메시지 정리

### 15:00~17:00: Render 배포 파일 준비

#### 팀원 A

- `render.yaml` 작성
- `.python-version`과 환경변수 키 확인
- Build/Start/Health 설정 확정

#### 팀원 E

- README에 Render 배포 절차 작성
- 배포 후 스모크 테스트 체크리스트 작성
- 환경변수 등록 목록 검토

#### 팀원 B, C, D

- 기능별 코드 리뷰
- 타입·명명·주석 일관성 정리
- 중요 결함 수정

### 17:00~18:00: Day 2 통합과 배포 후보 생성

필수 결과:

- [ ] 상품 CRUD 전체 완성
- [ ] Gemini 정상·실패 처리 완성
- [ ] 공통 응답·예외 완성
- [ ] `/health` 완성
- [ ] 자동 테스트 통과
- [ ] `render.yaml` 준비
- [ ] 배포용 환경변수 목록 확정
- [ ] 배포 후보 커밋 생성

Day 2 종료 시 P0 기능 개발을 끝낸다.

---

## Day 3 — 최종 QA, Render 배포, 운영 검증, 인수인계

### 09:00~10:00: 배포 전 보안·품질 점검

전원 체크:

- 실제 키가 추적 파일에 없는지 확인
- `.env`가 Git에서 제외되는지 확인
- `.env.example`이 자리표시자만 포함하는지 확인
- Python 3.12.7 확인
- requirements 새 환경 설치 확인
- 전체 테스트와 Ruff 통과
- Swagger 응답 모델 확인

### 10:00~11:30: 최종 결함 수정

| 결함 종류 | 담당 |
|---|---|
| 앱·설정·예외 | A |
| Supabase·상품 서비스 | B |
| Gemini·채팅 | C |
| 스키마·라우터 | D |
| 테스트·문서 | E |

11:30 이후에는 배포를 막는 P0/P1 결함만 수정한다.

### 11:30~12:00: 배포 승인

배포 승인 조건:

- [ ] 최소 2명이 최종 diff 확인
- [ ] 전체 테스트 통과
- [ ] DB 백업 또는 복구 가능성 확인
- [ ] Render 환경변수 준비
- [ ] 되돌릴 안정 커밋 기록
- [ ] `main` 병합 승인

### 13:00~14:00: Render 첫 배포

팀원 A가 배포하고 팀원 E가 단계와 결과를 기록한다.

1. `main`에 배포 후보 병합
2. Render Web Service 생성 또는 기존 서비스 갱신
3. Python 3.12.7 지정
4. 비밀 환경변수 등록
5. 빌드 시작
6. 빌드·런타임 로그 확인
7. `/health` 확인

팀원 B, C, D는 기능별 배포 오류에 즉시 대응한다.

### 14:00~15:00: 배포 스모크 테스트

실행 순서:

1. `GET /health`
2. `GET /docs`
3. `GET /products`
4. `POST /products`
5. 생성한 ID로 `GET /products/{id}`
6. `PUT /products/{id}`
7. `DELETE /products/{id}`
8. 삭제한 ID 재조회 후 404 확인
9. `POST /chat/gemini`
10. 빈 질문 요청 후 422 확인
11. Render 로그의 비밀값 노출 여부 확인

### 15:00 기능 동결

- 신규 기능 추가 금지
- 리팩터링 금지
- P0/P1 결함만 수정
- 수정할 때마다 전체 테스트와 해당 스모크 테스트 재실행

### 15:00~16:30: 결함 수정 또는 재배포

배포 실패 시 다음 순서로 판단한다.

1. 환경변수 누락 여부
2. Python 및 의존성 설치 문제
3. `app.main:app` import 문제
4. `0.0.0.0:$PORT` 바인딩 문제
5. `/health` 응답 문제
6. Supabase 키·RLS·권한 문제
7. Gemini 키·모델 문제

수정 범위가 커지면 무리하게 계속 변경하지 않고 마지막 안정 커밋으로 되돌린 후 핵심 원인을 기록한다.

### 16:30~17:30: 최종 문서와 인수인계

팀원 E가 취합하고 전원이 확인한다.

- 최종 API 목록
- 배포 URL
- Render 서비스 설정
- 환경변수 키 목록
- DB 적용 SQL과 적용 일시
- 테스트 결과
- 알려진 제한사항
- 키 재발급 절차
- 장애 시 로그 확인 위치
- 다음 개선 작업

### 17:30~18:00: 최종 승인

최종 완료 조건:

- [ ] Render 배포 성공
- [ ] 전체 스모크 테스트 통과
- [ ] 전체 자동 테스트 통과
- [ ] 치명적 또는 높은 결함 0건
- [ ] README와 계획서 최신 상태
- [ ] 팀원 전원이 실행·배포 구조 이해

---

## 16. 작업 의존성과 병렬화

```text
API·DB 계약 확정
├─→ 설정 모듈 ─→ Supabase Client ─→ 상품 서비스 ─→ 상품 라우터
├─→ DB SQL ────────────────────────────────┘
├─→ 채팅 스키마 ─→ Gemini 서비스 ─→ 채팅 라우터
└─→ 공통 응답·예외 ─────────────────→ 전체 라우터

전체 기능 통합
→ 자동 테스트
→ 헬스체크·Render 설정
→ 배포
→ 스모크 테스트
```

차단 관계:

- DB 컬럼이 확정되지 않으면 상품 서비스의 최종 구현을 병합하지 않는다.
- 공통 응답 타입이 확정되지 않으면 라우터 반환 타입을 최종 병합하지 않는다.
- 설정 인터페이스가 확정되지 않으면 서비스가 환경변수를 각각 직접 읽지 않는다.
- `/health`와 시작 명령이 검증되지 않으면 Render 배포를 승인하지 않는다.

---

## 17. PR 및 코드 리뷰 체크리스트

### 작성자

- [ ] 작업 범위가 티켓과 일치한다.
- [ ] 함수 인자와 반환 타입이 있다.
- [ ] docstring과 필요한 주석이 있다.
- [ ] 외부 예외가 처리된다.
- [ ] 실제 키와 개인 경로가 없다.
- [ ] 정상·실패 테스트를 추가했다.
- [ ] 전체 테스트 결과를 PR에 적었다.

### 리뷰어

- [ ] 라우터·서비스·스키마 책임이 섞이지 않았다.
- [ ] DB와 Pydantic 제약이 일치한다.
- [ ] 응답 구조와 상태 코드가 합의와 일치한다.
- [ ] 오류에 내부 정보가 노출되지 않는다.
- [ ] 명명과 import 스타일이 일관된다.
- [ ] 테스트가 실제 외부 서비스에 의존하지 않는다.
- [ ] 다른 팀원 작업과 충돌할 인터페이스 변경이 없다.

---

## 18. 최종 테스트 및 배포 보고서 양식

```markdown
## 배포 정보

- 배포 일시:
- 배포 담당자:
- Git commit SHA:
- Render 서비스 URL:
- Python 버전: 3.12.7
- Supabase 프로젝트 환경: development/production

## 자동 테스트

- compileall:
- ruff check:
- pytest:
- 전체 테스트 수:

## 스모크 테스트

- /health:
- /docs:
- 상품 생성:
- 상품 목록:
- 상품 단건:
- 상품 수정:
- 상품 삭제:
- Gemini 채팅:
- 오류 응답:

## 보안 확인

- Git 추적 파일의 비밀값:
- Render 환경변수 등록:
- RLS 활성화:
- 로그 비밀값 노출:

## 알려진 제한사항

- 내용:
- 영향:
- 임시 대응:
- 추후 작업:
```

---

## 19. 일정 지연 시 범위 조정

3일 안에 완료하지 못할 위험이 생기면 다음 순서로 범위를 줄인다.

### 먼저 제외할 항목

1. 페이지네이션
2. 검색 기능
3. 요청 ID와 고급 구조화 로그
4. `/ready` DB 준비 상태 확인
5. API 경로의 하위 호환성 유지
6. 추가적인 리팩터링

### 반드시 유지할 항목

1. 비밀키 보호와 키 재발급
2. 상품 CRUD
3. Gemini 정상·실패 처리
4. DB 제약과 RLS
5. 공통 오류 응답
6. 핵심 테스트
7. `/health`
8. Render 배포

---

## 20. 공식 문서 참고

배포와 보안 설정은 변경될 수 있으므로 실제 작업 시 아래 공식 문서를 다시 확인한다.

- [Render FastAPI 배포 가이드](https://render.com/docs/deploy-fastapi)
- [Render Web Services와 포트 바인딩](https://render.com/docs/web-services)
- [Render Health Checks](https://render.com/docs/health-checks)
- [Render 지원 언어와 버전 지정](https://render.com/docs/language-support)
- [Render Blueprint YAML Reference](https://render.com/docs/blueprint-spec)
- [Supabase Python 설치 및 Data API 권한](https://supabase.com/docs/reference/python/installing)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [Supabase API 보안](https://supabase.com/docs/guides/api/securing-your-api)
- [Supabase API 키 이해하기](https://supabase.com/docs/guides/getting-started/api-keys)

---

## 21. 최종 Definition of Done

프로젝트는 아래 조건을 모두 충족해야 완료로 판단한다.

- [ ] Python 3.12.7에서 앱과 테스트가 실행된다.
- [ ] Supabase PostgreSQL 테이블과 샘플 데이터가 준비되어 있다.
- [ ] RLS와 서버 전용 키 정책이 적용되어 있다.
- [ ] Gemini 채팅 API가 정상 동작한다.
- [ ] 상품 생성·목록·단건·수정·삭제가 정상 동작한다.
- [ ] 모든 공개 함수에 일관된 타입 힌트가 있다.
- [ ] 성공과 실패 응답 구조가 통일되어 있다.
- [ ] 외부 API와 DB 예외가 안전하게 변환된다.
- [ ] 핵심 정상·실패·경계값 자동 테스트가 통과한다.
- [ ] 실제 비밀값이 저장소에 없다.
- [ ] Render가 `0.0.0.0:$PORT`에서 앱을 실행한다.
- [ ] Render 헬스체크가 `/health`에서 통과한다.
- [ ] 배포된 URL에서 전체 스모크 테스트가 통과한다.
- [ ] README와 개발·배포 기록이 최신 상태다.
- [ ] 알려진 제한사항과 후속 작업이 문서화되어 있다.

