# FastAPI Gemini·Supabase 프로젝트 바이브 코딩 실행 가이드

## 1. 문서 목적

이 문서는 `pre_plan.md`의 설계 기준과 `dev_plan.md`의 3일·5인 개발 일정을 실제 바이브 코딩 작업으로 실행하기 위한 단계별 가이드다.

바이브 코딩은 AI에게 한 번에 프로젝트 전체를 만들어 달라고 요청하는 방식이 아니다. 작은 작업 단위마다 다음 과정을 반복한다.

```text
목표 확인
→ AI에게 현재 코드 조사 요청
→ 변경 범위 합의
→ 작은 단위 구현
→ 자동 테스트
→ 사람이 변경 내용 검토
→ 커밋
→ 다음 단계 진행
```

각 단계에는 다음 항목을 포함한다.

- 사람이 먼저 확인할 내용
- AI에게 전달할 프롬프트
- AI가 수정할 수 있는 파일 범위
- 예상 산출물
- 자동 검증 명령
- 사람이 직접 확인할 내용
- 완료 조건
- 실패했을 때의 대응

---

## 2. 확정 개발 조건

| 항목 | 내용 |
|---|---|
| Python | 3.12.7 |
| Backend | FastAPI |
| Database | Supabase PostgreSQL |
| AI API | Google Gemini API |
| Deploy | Render Web Service |
| Team | 5명 |
| Period | 3일 |
| Test | pytest + FastAPI TestClient |
| Code quality | Ruff, 타입 힌트, docstring |

### 최종 결과

- Gemini 채팅 API
- Supabase 상품 CRUD API
- 공통 성공·실패 응답
- 설정 검증과 전역 예외 처리
- `/health` 엔드포인트
- 자동 테스트
- Supabase 테이블·인덱스·RLS·샘플 데이터 SQL
- Render 배포 설정
- README와 검증 결과

---

## 3. 바이브 코딩 핵심 원칙

### 3.1. 한 번에 하나의 책임만 구현한다

좋은 요청:

```text
ProductCreate, ProductUpdate, ProductPublic 스키마와 해당 경계값 테스트만 구현해 줘.
라우터와 서비스는 수정하지 마.
```

피해야 할 요청:

```text
전체 프로젝트를 완성해 줘.
```

작업 범위가 작아야 변경 내용을 사람이 이해하고 테스트할 수 있다.

### 3.2. AI가 코드를 보기 전에 추측하게 하지 않는다

모든 구현 프롬프트에는 다음 요청을 포함한다.

```text
먼저 관련 파일과 pre_plan.md, dev_plan.md를 읽고 현재 구현을 요약해 줘.
기존 변경사항을 보존하고 관련 없는 파일은 수정하지 마.
```

### 3.3. 계획과 구현을 분리한다

복잡한 단계는 두 번의 요청으로 나눈다.

1. 조사 및 구현 계획 요청
2. 계획 검토 후 구현 요청

인터페이스, DB 스키마, 공통 응답처럼 여러 파일에 영향을 주는 작업은 반드시 계획부터 확인한다.

### 3.4. 테스트가 통과해야 다음 단계로 이동한다

각 단계 종료 시 최소한 다음을 실행한다.

```powershell
python -m compileall -q app tests
python -m pytest -q
```

Ruff 설치 후에는 다음도 실행한다.

```powershell
python -m ruff check app tests
```

### 3.5. 실패한 테스트를 삭제하거나 약화하지 않는다

AI가 테스트를 통과시키기 위해 다음 행동을 하지 못하도록 명시한다.

- 실패 테스트 삭제
- 의미 있는 assert 제거
- 모든 예외를 무조건 성공 처리
- 타입을 모두 `Any`로 변경
- 검증 조건 완화
- mock이 실제 구현을 전혀 호출하지 않게 변경

### 3.6. 비밀값을 프롬프트에 넣지 않는다

다음 값은 AI 대화, 코드, Markdown, 커밋에 복사하지 않는다.

- Gemini API 키
- Supabase service-role 또는 secret 키
- 실제 `.env` 내용
- 인증 토큰
- DB 비밀번호

AI에는 환경변수의 이름만 알려 준다.

### 3.7. 실제 외부 변경은 사람이 승인한다

다음 작업은 AI가 제안할 수 있지만 최종 실행은 담당자가 대상과 영향을 확인한다.

- Supabase SQL 실행
- 테이블 삭제 또는 마이그레이션
- 키 폐기·재발급
- Render 환경변수 등록
- Render 배포
- Git push, merge, rollback

---

## 4. AI에게 매번 제공할 공통 컨텍스트

새 AI 작업을 시작할 때 아래 템플릿을 붙여 넣는다.

```text
프로젝트 정보:
- Python 3.12.7
- FastAPI 백엔드
- Supabase PostgreSQL 상품 CRUD
- Google Gemini 채팅 API
- Render Web Service 배포
- 개발 인원 5명, 개발 기간 3일

기준 문서:
- pre_plan.md: 요구사항, 설계, DB SQL, 품질 기준
- dev_plan.md: 담당자, 일정, 구현 순서, 배포 기준
- vibe_coding.md: 현재 실행 단계

공통 작업 규칙:
1. 먼저 관련 파일과 기준 문서를 읽는다.
2. 기존 사용자 변경사항을 보존한다.
3. 요청 범위 밖의 파일은 수정하지 않는다.
4. 모든 공개 함수에 인자와 반환 타입을 작성한다.
5. 초보자가 이해할 수 있는 docstring과 필요한 주석을 유지한다.
6. 외부 SDK 예외와 비밀값을 사용자 응답에 노출하지 않는다.
7. 구현 후 compileall, pytest, 가능한 경우 Ruff를 실행한다.
8. 실패 테스트를 삭제하거나 약화하지 않는다.
9. 수정 파일과 검증 결과를 마지막에 요약한다.
10. 실제 비밀값을 읽거나 출력하지 않는다.
```

---

## 5. 팀별 바이브 코딩 작업 영역

동시에 같은 파일을 수정하면 충돌이 발생하므로 1차 소유자를 정한다.

| 팀원 | 작업 영역 | 주 수정 파일 |
|---|---|---|
| A | 통합·설정·예외·배포 | `app/main.py`, `app/core/config.py`, `app/core/exceptions.py`, `app/core/exception_handlers.py`, `render.yaml` |
| B | DB·상품 서비스 | `sql/schema.sql`, `app/core/supabase_client.py`, `app/services/product_service.py` |
| C | Gemini·채팅 | `app/schemas/chat_schema.py`, `app/services/chat_service.py`, `app/routers/chat_router.py` |
| D | 상품 스키마·라우터·공통 응답 | `app/core/api_response.py`, `app/schemas/product_schema.py`, `app/routers/product_router.py` |
| E | 테스트·문서 | `tests/`, `README.md`, 테스트·배포 결과 문서 |

### 공유 파일 변경 규칙

- 공유 파일을 수정하기 전 담당자에게 알린다.
- AI에게 허용 파일 목록을 명시한다.
- 다른 팀원의 브랜치 파일을 동시에 포맷하지 않는다.
- 대규모 전체 포맷은 통합 담당자가 정해진 시점에 한 번 수행한다.
- 테스트 담당자는 제품 코드를 임의로 고치지 않고 실패 원인을 담당자에게 전달한다.

---

## 6. 작업 단계 공통 사이클

모든 단계에서 다음 8개 절차를 반복한다.

### 1단계: 현재 상태 조사

```text
이 작업과 관련된 파일을 먼저 읽어 줘.
현재 동작, 타입 계약, 테스트 상태, 주의할 기존 변경사항을 요약해 줘.
아직 파일은 수정하지 마.
```

### 2단계: 작업 계획 확인

```text
요구사항을 만족하기 위한 최소 변경 계획을 파일별로 작성해 줘.
변경하지 않을 파일과 하위 호환성 위험도 함께 알려 줘.
아직 구현하지 마.
```

### 3단계: 구현 요청

```text
확인한 계획대로 구현해 줘.
허용 파일은 다음과 같아: <파일 목록>
관련 없는 리팩터링과 의존성 추가는 하지 마.
```

### 4단계: 자동 검증

```text
변경한 코드의 문법 검사와 관련 테스트를 실행해 줘.
실패하면 원인을 분석하고 요청 범위 안에서만 수정해 줘.
```

### 5단계: 변경 리뷰

```text
이번 변경 diff를 검토해 줘.
요구사항 누락, 예외 처리 누락, 타입 불일치, 보안 문제, 테스트가 실제 동작을 검증하는지 확인해 줘.
파일은 수정하지 말고 발견 사항만 우선순위별로 알려 줘.
```

### 6단계: 발견 사항 수정

높음 또는 중간 문제만 선별해 수정한다. 낮음 수준의 스타일 변경은 일정과 충돌 위험을 보고 결정한다.

### 7단계: 사람의 직접 확인

- diff를 읽는다.
- API 계약과 계획 문서가 일치하는지 본다.
- 테스트가 너무 단순하거나 mock만 검증하지 않는지 본다.
- 비밀값과 개인 경로가 없는지 확인한다.

### 8단계: 커밋

커밋 메시지 예시:

```text
feat: add validated product schemas
feat: implement Supabase product CRUD
feat: handle Gemini service errors
test: cover product router error cases
chore: configure Render deployment
docs: document setup and API usage
```

---

## 7. Day 1 바이브 코딩 상세 진행

## Stage 0. 저장소 안전 점검

담당: 팀원 A + E  
예상 시간: 30분

### 목표

- 기존 변경사항을 잃지 않는다.
- 실제 키 노출 여부를 파악한다.
- 작업 전 테스트 기준점을 만든다.

### AI 프롬프트

```text
현재 저장소를 읽기 전용으로 점검해 줘.

확인 항목:
1. Git 변경 파일과 새 파일
2. 모든 Python 파일 목록
3. 테스트 실행 방법과 현재 결과
4. .env와 .env.example의 Git 추적 여부
5. 실제 비밀값이 추적 대상 파일에 들어 있을 가능성
6. Python 버전 고정 파일 존재 여부
7. Render 설정 파일 존재 여부

주의:
- 비밀값의 실제 내용은 출력하지 말고 존재 여부와 변수 이름만 알려 줘.
- 파일을 수정하지 마.
- 삭제, reset, checkout을 실행하지 마.
```

### 사람이 확인할 내용

- `.env.example`에 실제 형식의 키가 있으면 즉시 폐기·재발급한다.
- Git 이력에 키가 들어갔는지 별도로 확인한다.
- 기존 사용자 변경 파일을 기록한다.

### 완료 조건

- [ ] 현재 테스트 결과 기록
- [ ] 비밀값 대응 완료 또는 담당자 지정
- [ ] 기존 변경 파일 목록 공유
- [ ] 작업 브랜치 생성

---

## Stage 1. Python 3.12.7 개발 환경 고정

담당: 팀원 A  
예상 시간: 30분

### 목표

로컬과 Render가 동일한 Python 3.12.7을 사용하도록 만든다.

### AI 프롬프트

```text
Python 3.12.7 환경 고정 작업만 진행해 줘.

요구사항:
1. 프로젝트 루트에 .python-version이 없으면 3.12.7로 생성한다.
2. requirements.txt의 직접 의존성과 현재 import를 비교한다.
3. Python 3.12.7과 명백히 호환되지 않는 설정이 있는지 확인한다.
4. 의존성을 임의로 대규모 업그레이드하지 않는다.
5. 변경 후 Python 버전, import, compileall, 기존 pytest를 확인한다.

허용 파일:
- .python-version
- requirements.txt는 꼭 필요한 경우에만 수정

실제 환경변수와 비밀값은 읽거나 출력하지 마.
```

### 검증

```powershell
python --version
python -m compileall -q app tests
python -m pytest -q
```

### 완료 조건

- [ ] `Python 3.12.7` 확인
- [ ] `.python-version` 존재
- [ ] 의존성 설치 성공
- [ ] 기준 테스트 통과

---

## Stage 2. API와 데이터 계약 확정

담당: 전원, 진행: 팀원 A  
예상 시간: 30분

### 목표

병렬 작업 전에 경로, 모델, 상태 코드, 서비스 반환 규칙을 확정한다.

### AI 프롬프트

```text
pre_plan.md와 dev_plan.md, 현재 라우터·스키마·서비스를 비교해 줘.
다음 항목의 불일치만 표로 정리해 줘.

- API 경로
- 성공 상태 코드
- 성공·실패 응답 구조
- Product 필드와 제약
- Chat 필드와 제약
- 서비스 함수 이름과 반환 타입
- 데이터 없음 처리 방식
- DB 컬럼 타입과 Pydantic 타입

각 항목마다 현재 구현, 계획 기준, 팀이 결정해야 할 선택지를 표시해 줘.
파일은 수정하지 마.
```

### 팀 결정 기록

아래 표를 회의 중 확정한다.

| 항목 | 최종 선택 |
|---|---|
| 상품 API 경로 | |
| 생성 성공 코드 | |
| 실패 응답 형식 | |
| 상품 ID 방식 | |
| 목록 정렬 | |
| 설정 라이브러리 | |
| service-role/secret 키 변수명 | |

### 완료 조건

- [ ] 팀원 5명이 같은 API 계약 사용
- [ ] 이후 변경 시 팀원 A 승인 필요
- [ ] 테스트 담당자에게 계약 전달

---

## Stage 3. Supabase SQL 작성과 검증

담당: 팀원 B, 리뷰: 팀원 A  
예상 시간: 1시간

### 목표

`pre_plan.md`의 SQL을 실제 실행 가능한 `sql/schema.sql`로 정리한다.

### AI 조사 프롬프트

```text
pre_plan.md의 데이터베이스 설계와 현재 sql/schema.sql을 비교해 줘.

확인 항목:
- products 컬럼과 타입
- NOT NULL, PK, CHECK 제약
- price >= 1 일치 여부
- TIMESTAMPTZ 사용 여부
- 공백 이름 차단
- 최신순 인덱스
- RLS
- 샘플 데이터 10건
- 여러 번 실행 가능한 ON CONFLICT

기존 운영 데이터가 있을 때 위험한 변경도 알려 줘.
아직 SQL 파일은 수정하지 마.
```

### AI 구현 프롬프트

```text
확인한 기준대로 sql/schema.sql만 수정해 줘.

요구사항:
1. DROP TABLE을 사용하지 않는다.
2. public.products를 명시한다.
3. 기존 테이블 생성, 설명, 인덱스, RLS, 샘플 데이터, 확인 SELECT를 구역별로 주석 처리한다.
4. 샘플 INSERT는 ON CONFLICT로 재실행 가능하게 한다.
5. 실제 키나 프로젝트 URL은 포함하지 않는다.
6. 기존 테이블의 타입이 다른 경우 CREATE TABLE IF NOT EXISTS만으로 변경되지 않는다는 경고를 주석으로 남긴다.
```

### 사람의 실행 절차

1. Supabase Dashboard에서 대상 프로젝트를 확인한다.
2. 운영 데이터 여부를 확인한다.
3. SQL Editor에 SQL을 붙여 넣는다.
4. 실행 전에 `DROP`, `TRUNCATE`, 광범위한 `DELETE`가 없는지 확인한다.
5. 실행한다.
6. 샘플 데이터 10건을 확인한다.
7. RLS와 인덱스를 확인한다.

### 완료 조건

- [ ] SQL 파일 리뷰 완료
- [ ] Supabase 적용 성공
- [ ] 샘플 데이터 10건
- [ ] 가격 0과 공백 이름 거부
- [ ] RLS 활성화

---

## Stage 4. 공통 설정 모듈 구현

담당: 팀원 A  
예상 시간: 1시간

### AI 프롬프트

```text
공통 설정 모듈만 구현해 줘.

기준:
- Python 3.12.7
- pre_plan.md 11장
- dev_plan.md 8장

요구사항:
1. app/core/config.py에서 설정을 한 곳에 모은다.
2. GEMINI_API_KEY, GEMINI_MODEL, SUPABASE_URL, 서버 전용 Supabase 키를 관리한다.
3. 필수값 누락과 예시 값을 명확한 설정 예외로 처리할 수 있게 한다.
4. 오류 메시지에 실제 키, URL 전체, 개인 절대경로를 넣지 않는다.
5. 테스트가 설정을 대체하기 쉬운 구조로 만든다.
6. 기존 chat_config.py와 supabase_client.py의 중복 로딩을 분석하고 최소 변경한다.
7. 관련 없는 라우터와 서비스는 수정하지 않는다.
8. 설정 정상·누락 테스트를 추가한다.

허용 파일:
- app/core/config.py
- app/core/chat_config.py
- app/core/supabase_client.py의 설정 관련 부분
- tests의 설정 테스트 파일
```

### 검증 질문

```text
앱 import 시 외부 네트워크 연결이 발생하는지 확인해 줘.
테스트 import만으로 실제 .env가 반드시 필요해지는지도 확인해 줘.
문제가 있으면 원인과 최소 수정안을 알려 줘.
```

### 완료 조건

- [ ] 설정 로딩 위치 단일화
- [ ] 누락된 설정 오류 테스트
- [ ] 실제 키 출력 없음
- [ ] import만으로 외부 요청 없음

---

## Stage 5. Pydantic 스키마 구현

담당: 채팅은 C, 상품은 D  
예상 시간: 1시간

### 상품 스키마 AI 프롬프트

```text
상품 Pydantic 스키마와 스키마 단위 테스트만 구현해 줘.

요구사항:
- ProductCreate: name 1~50자, price >= 1
- ProductUpdate: PUT 기준 name과 price 모두 필수
- ProductPublic: id str, name str, price int, created_at datetime
- 상품명 앞뒤 공백 제거
- 공백만 있는 이름 거부
- Swagger examples 유지
- 초보자가 이해할 수 있는 docstring과 필요한 주석

필수 테스트:
- 정상 값
- 이름 1자, 50자, 51자
- 빈 이름과 공백 이름
- 가격 1, 0, 음수

허용 파일:
- app/schemas/product_schema.py
- tests/test_product_schema.py
```

### 채팅 스키마 AI 프롬프트

```text
채팅 Pydantic 스키마와 스키마 단위 테스트만 구현해 줘.

요구사항:
- user_id: 앞뒤 공백 제거 후 1~100자
- prompt: 앞뒤 공백 제거 후 1~4000자
- answer: 비어 있지 않은 문자열
- Swagger examples 유지
- Pydantic 버전에 맞는 검증 방식을 사용

필수 테스트:
- 정상 요청
- 빈 값과 공백 값
- 최대 길이 경계
- 최대 길이 초과

허용 파일:
- app/schemas/chat_schema.py
- tests/test_chat_schema.py
```

### 통합 주의

두 팀원이 서로의 스키마 파일을 포맷하거나 수정하지 않는다.

### 완료 조건

- [ ] Pydantic과 DB 제약 일치
- [ ] 경계값 테스트 통과
- [ ] Swagger 예시 존재
- [ ] 모든 필드 타입 명확

---

## Stage 6. 공통 응답과 프로젝트 예외 구현

담당: 팀원 D, 통합: 팀원 A  
예상 시간: 1시간 30분

### AI 계획 프롬프트

```text
현재 ApiResponse와 FastAPI 오류 응답을 분석해 줘.
ApiResponse[T], 프로젝트 예외, 전역 예외 핸들러를 적용할 최소 설계를 작성해 줘.

반드시 포함:
- 성공과 실패의 동일한 JSON 필드
- 404, 422, 500, 502, 503 매핑
- SDK 원문과 비밀값 비노출
- OpenAPI 반환 타입
- 기존 테스트에 미치는 영향

아직 파일은 수정하지 마.
```

### AI 구현 프롬프트

```text
승인된 설계대로 공통 응답과 예외 처리만 구현해 줘.

허용 파일:
- app/core/api_response.py
- app/core/exceptions.py
- app/core/exception_handlers.py
- app/main.py의 handler 등록 부분
- 관련 테스트 파일

요구사항:
1. ApiResponse[T] 제네릭 사용
2. AppError 부모 예외 정의
3. ConfigurationError, ExternalServiceError, ExternalResponseError, ProductNotFoundError 정의
4. FastAPI 전역 핸들러 등록
5. RequestValidationError도 공통 실패 응답으로 변환
6. 예상하지 못한 예외는 사용자에게 내부 정보를 숨김
7. 테스트에서는 오류 구조와 상태 코드를 검증
```

### 완료 조건

- [ ] 성공·실패 필드 통일
- [ ] 422 공통 응답
- [ ] 500 내부 정보 비노출
- [ ] 예외별 테스트 통과
- [ ] 기존 정상 테스트 통과

---

## Stage 7. Day 1 통합 검증

담당: 팀원 A + E  
예상 시간: 1시간

### AI 리뷰 프롬프트

```text
Day 1 통합 결과를 코드 리뷰해 줘.
파일은 수정하지 말고 다음 기준으로 발견 사항을 우선순위별로 알려 줘.

1. Python 3.12.7 호환성
2. DB와 Pydantic 제약 일치
3. 설정 중복과 import 부작용
4. 공통 응답 타입
5. 예외 상태 코드
6. 실제 키나 개인 경로 노출
7. 테스트 누락
8. 팀원 파일 간 인터페이스 충돌
```

### 통합 명령

```powershell
python -m compileall -q app tests
python -m pytest -q
python -m ruff check app tests
```

### 다음 날 진행 조건

- 높은 우선순위 문제 0건
- 설정·스키마·예외 인터페이스 확정
- DB 적용 완료
- 전체 테스트 통과

---

## 8. Day 2 바이브 코딩 상세 진행

## Stage 8. Supabase Client 구현

담당: 팀원 B  
예상 시간: 45분

### AI 프롬프트

```text
Supabase 공통 Client 생성 부분만 정리해 줘.

요구사항:
1. core/config.py의 검증된 설정을 사용한다.
2. get_supabase() -> Client 반환 타입을 유지한다.
3. service-role 또는 secret 키는 서버에서만 사용한다는 설명을 유지한다.
4. 환경변수 중복 로딩과 하드코딩 경로를 제거한다.
5. import 시 실제 Supabase 연결을 만들지 않는다.
6. 테스트에서 create_client를 monkeypatch할 수 있게 한다.
7. 실제 키는 읽거나 출력하지 않는다.

허용 파일:
- app/core/supabase_client.py
- tests/test_supabase_client.py
```

### 완료 조건

- [ ] Client 생성 공통화
- [ ] 설정 누락 테스트
- [ ] 실제 네트워크 없는 단위 테스트
- [ ] 비밀값 비노출

---

## Stage 9. 상품 CRUD 서비스 구현

담당: 팀원 B  
예상 시간: 2시간

CRUD를 한 번에 구현하더라도 각 함수가 끝날 때 테스트한다.

### 9-1. 상품 생성 프롬프트

```text
product_service.py의 상품 생성 기능과 해당 서비스 테스트만 구현해 줘.

요구사항:
- ProductCreate 입력
- 현재 합의한 TEXT ID 정책 사용
- Asia/Seoul 시간대 포함 created_at
- Supabase insert 실행
- 반환 데이터 존재 확인
- ProductPublic.model_validate 사용
- Supabase SDK 오류를 ExternalServiceError로 변환
- 빈 result.data는 ExternalResponseError 또는 합의한 생성 실패 예외로 처리

기존 조회·수정·삭제 함수는 변경하지 마.
```

### 9-2. 단건·목록 조회 프롬프트

```text
상품 단건 조회와 목록 조회만 구현해 줘.

요구사항:
- 단건은 id 조건 사용, 없으면 None
- 목록은 created_at DESC, id DESC
- 빈 목록은 []
- 모든 DB 행은 ProductPublic 검증
- SDK 오류 변환
- 단건 성공·없음·오류 테스트
- 목록 여러 건·빈 목록·정렬 테스트
```

### 9-3. 수정·삭제 프롬프트

```text
상품 수정과 삭제 서비스만 구현해 줘.

요구사항:
- ID 조건을 반드시 사용
- 수정은 name, price 전체 갱신
- 대상이 없으면 None
- 반환 행을 ProductPublic으로 검증
- SDK 오류 변환
- 성공·대상 없음·SDK 실패 테스트
```

### 서비스 리뷰 프롬프트

```text
product_service.py를 읽기 전용으로 리뷰해 줘.
특히 잘못된 행 전체 수정·삭제 위험, ID 조건 누락, result.data가 None인 경우,
스키마 검증 누락, 타입 불일치, 정렬 누락을 확인해 줘.
```

### 완료 조건

- [ ] 생성 테스트
- [ ] 단건 조회 테스트
- [ ] 목록·정렬 테스트
- [ ] 수정 테스트
- [ ] 삭제 테스트
- [ ] 모든 SDK 실패 테스트

---

## Stage 10. 상품 라우터 구현

담당: 팀원 D  
예상 시간: 1시간 30분

### AI 프롬프트

```text
확정된 상품 API 계약에 따라 product_router.py와 라우터 테스트만 구현해 줘.

요구사항:
- POST /products → 201
- GET /products → 200, 빈 목록 허용
- GET /products/{product_id} → 200 또는 404
- PUT /products/{product_id} → 200 또는 404
- DELETE /products/{product_id} → 200 또는 404
- ApiResponse[ProductPublic] 또는 ApiResponse[list[ProductPublic]] 반환 타입
- 라우터는 Supabase를 직접 호출하지 않음
- 서비스 예외는 전역 핸들러에 맡김
- 엔드포인트 함수 이름은 동사_대상 형식
- 각 정상·404·422 테스트

허용 파일:
- app/routers/product_router.py
- tests/test_product_router.py

기존 경로 호환 여부는 Stage 2 결정에 따른다.
```

### 완료 조건

- [ ] CRUD 상태 코드 정확
- [ ] 없는 데이터 404
- [ ] 공통 응답 형식
- [ ] 서비스 호출 인자 검증
- [ ] 라우터에 DB 코드 없음

---

## Stage 11. Gemini 서비스 구현

담당: 팀원 C  
예상 시간: 1시간 30분

### AI 프롬프트

```text
Gemini 서비스와 서비스 단위 테스트만 구현해 줘.

요구사항:
1. core/config.py의 API 키와 모델 설정 사용
2. Google GenAI Client 생성
3. ChatRequest.prompt 전달
4. SDK 예외를 ExternalServiceError로 변환
5. response.text가 None 또는 공백이면 ExternalResponseError
6. 정상 문자열을 ChatResponse로 반환
7. user_id는 현재 Gemini contents에 넣지 않음
8. 프롬프트와 사용자 ID를 로그에 남기지 않음
9. 테스트에서 실제 네트워크를 호출하지 않음

필수 테스트:
- 정상 응답
- 설정 누락
- SDK 예외
- response.text None
- 공백 응답

허용 파일:
- app/services/chat_service.py
- tests/test_chat_service.py
```

### 수동 연동 전 질문

```text
실제 Gemini 호출 전에 실행될 코드 경로를 검토해 줘.
키 또는 질문 내용이 로그나 예외 문자열로 노출될 가능성을 알려 줘.
파일은 수정하지 마.
```

### 완료 조건

- [ ] 정상 mock 테스트
- [ ] SDK 오류 처리
- [ ] 빈 응답 처리
- [ ] 비밀값·질문 로그 없음
- [ ] 실제 API 수동 호출 1회 성공

---

## Stage 12. 채팅 라우터 구현

담당: 팀원 C  
예상 시간: 45분

### AI 프롬프트

```text
채팅 라우터와 라우터 테스트만 구현해 줘.

요구사항:
- POST /chat/gemini
- ChatRequest 입력
- call_gemini 서비스 호출
- ApiResponse[ChatResponse] 반환
- 성공 200
- 빈 값 422
- 외부 서비스 오류는 전역 핸들러에 위임
- 사용하지 않는 import 제거
- 실제 Gemini는 테스트에서 monkeypatch

허용 파일:
- app/routers/chat_router.py
- tests/test_chat_router.py
```

### 완료 조건

- [ ] 정상 답변 200
- [ ] 빈 질문 422
- [ ] 공통 응답 형식
- [ ] 실제 외부 호출 없는 테스트

---

## Stage 13. 전체 테스트 보강

담당: 팀원 E, 결함 수정: 각 담당자  
예상 시간: 2시간

### AI 테스트 감사 프롬프트

```text
pre_plan.md 15장과 dev_plan.md 12장의 테스트 목록을 현재 tests와 비교해 줘.

표 형식으로 다음을 알려 줘.
- 요구 테스트
- 현재 존재 여부
- 검증하는 코드 경로
- 빠진 assert
- mock이 너무 강해서 실제 로직을 우회하는지
- 추가할 테스트 파일과 함수 이름

아직 파일은 수정하지 마.
```

### AI 구현 프롬프트

```text
감사 결과에서 빠진 P0/P1 테스트만 추가해 줘.

규칙:
1. 제품 코드는 수정하지 않는다.
2. 실패하는 테스트가 나오면 원인을 보고하고 담당 모듈을 알려 준다.
3. 실제 Gemini와 Supabase를 호출하지 않는다.
4. 상태 코드, 응답 구조, 핵심 데이터까지 assert한다.
5. 테스트끼리 상태를 공유하지 않는다.
6. 실패 테스트를 skip하지 않는다.

허용 파일:
- tests/
```

### 결함 전달 템플릿

```text
실패 테스트:
예상 결과:
실제 결과:
재현 명령:
관련 파일:
추정 원인:
제품 코드 담당자:
```

### 완료 조건

- [ ] P0/P1 테스트 목록 충족
- [ ] 외부 네트워크 없는 전체 테스트
- [ ] 전체 테스트 반복 실행 성공
- [ ] skip 또는 xfail로 숨긴 핵심 테스트 없음

---

## Stage 14. Day 2 통합 리뷰

담당: 팀원 A + 전원  
예상 시간: 1시간

### AI 리뷰 프롬프트

```text
현재 전체 프로젝트를 배포 전 코드 리뷰해 줘.
파일을 수정하지 말고 실제 결함만 우선순위별로 보고해 줘.

검토 기준:
1. 코드 일관성
2. 인자와 반환 타입 일관성
3. 예외 처리
4. 공통 모듈 재사용
5. 명명 규칙
6. 주석과 실제 동작 일치
7. Supabase 행 조건 누락 위험
8. Gemini 빈 응답
9. 비밀값 노출
10. Render import와 시작 가능성
11. 테스트가 놓친 핵심 분기

각 발견 사항에 파일과 라인, 영향, 최소 수정안을 포함해 줘.
```

### 수정 규칙

- 높은 문제는 Day 2에 모두 해결한다.
- 중간 문제는 배포 영향 여부로 결정한다.
- 낮은 스타일 문제는 기능 동결 전 한 번만 정리한다.

---

## 9. Day 3 바이브 코딩 상세 진행

## Stage 15. 헬스체크 구현

담당: 팀원 A, 테스트: E  
예상 시간: 30분

### AI 프롬프트

```text
Render용 GET /health 엔드포인트와 테스트만 추가해 줘.

요구사항:
- 외부 Gemini 호출 금지
- 비용이 드는 작업 금지
- 기본적으로 FastAPI 프로세스가 응답 가능한지만 확인
- 200과 간단한 JSON 반환
- 기존 라우터 등록에 영향 없음
- 테스트 추가

허용 파일:
- app/main.py 또는 별도 health router
- 관련 테스트 파일
```

### 완료 조건

- [ ] 로컬 `/health` 200
- [ ] 외부 서비스 장애와 무관하게 응답
- [ ] 자동 테스트 통과

---

## Stage 16. Render 설정 파일 구현

담당: 팀원 A, 리뷰: E  
예상 시간: 45분

### AI 프롬프트

```text
Render 배포 설정만 준비해 줘.

요구사항:
- Python 3.12.7
- runtime: python
- buildCommand: pip install -r requirements.txt
- startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
- healthCheckPath: /health
- 실제 비밀값은 render.yaml에 작성하지 않음
- GEMINI_API_KEY, GEMINI_MODEL, SUPABASE_URL, 서버 전용 Supabase 키는 sync: false
- 현재 저장소 구조에서 app.main:app import가 가능한지 검증

허용 파일:
- render.yaml
- .python-version
- requirements.txt의 누락된 직접 의존성
- 배포 설정 테스트 또는 문서

변경 후 로컬에서 시작 명령에 해당하는 import와 /health를 확인해 줘.
```

### 사람의 확인

- Render Dashboard에서 환경변수를 직접 입력한다.
- AI 대화에 실제 값을 붙여 넣지 않는다.
- 서비스 브랜치와 배포 커밋 SHA를 확인한다.

### 완료 조건

- [ ] `render.yaml` 구문 검토
- [ ] Python 3.12.7 명시
- [ ] `$PORT` 사용
- [ ] `/health` 설정
- [ ] 비밀값 없음

---

## Stage 17. README와 실행 문서 완성

담당: 팀원 E  
예상 시간: 1시간

### AI 프롬프트

```text
현재 구현을 기준으로 README.md를 검증하고 필요한 부분만 갱신해 줘.

반드시 포함:
- Python 3.12.7
- 가상환경 생성과 설치
- 비밀값 없는 .env 예시
- 로컬 실행 명령
- 테스트와 Ruff 명령
- 실제 API 경로와 요청·응답 예시
- Supabase schema.sql 적용 방법
- Render 배포 개요
- /health와 /docs
- service-role/secret 키 보안 경고

주의:
- 계획에만 있고 아직 구현되지 않은 기능을 완료된 것처럼 쓰지 않는다.
- 실제 키, 실제 프로젝트 URL, 개인 경로를 쓰지 않는다.
- README의 기존 유용한 내용을 보존한다.
```

### 완료 조건

- [ ] 신규 팀원이 README만 보고 실행 가능
- [ ] API 경로가 실제 코드와 일치
- [ ] 명령어가 현재 OS와 프로젝트 구조에서 유효
- [ ] 비밀값 없음

---

## Stage 18. 배포 전 최종 감사

담당: 전원, 진행: 팀원 A  
예상 시간: 1시간

### AI 프롬프트

```text
배포 전 최종 감사를 읽기 전용으로 수행해 줘.

확인 항목:
- Python 3.12.7 고정
- requirements 직접 의존성
- app.main:app import
- /health 200
- 전체 API 경로
- 공통 성공·실패 응답
- DB와 Pydantic 제약 일치
- RLS와 서버 전용 키 정책 문서화
- Render의 0.0.0.0:$PORT 설정
- 실제 키 또는 토큰 패턴
- 개인 로컬 절대경로
- 전체 테스트 결과
- 미추적 필수 파일

파일은 수정하지 말고 배포 차단, 배포 후 수정 가능으로 나누어 보고해 줘.
비밀값 후보를 발견해도 실제 내용은 출력하지 마.
```

### 자동 검증

```powershell
python --version
python -m compileall -q app tests
python -m ruff check app tests
python -m pytest -q
```

### 배포 승인 조건

- 배포 차단 문제 0건
- 전체 테스트 통과
- 최소 2명 diff 리뷰
- 비밀값 점검 완료
- 되돌릴 커밋 SHA 기록

---

## Stage 19. Render 배포

담당: 팀원 A, 기록: E  
예상 시간: 1시간

### 사람의 실행 순서

1. 검증된 변경을 `main`에 병합한다.
2. 배포 커밋 SHA를 기록한다.
3. Render Web Service를 생성하거나 기존 서비스를 연다.
4. 저장소와 `main` 브랜치를 연결한다.
5. Runtime을 Python으로 선택한다.
6. Python 3.12.7을 지정한다.
7. Build Command를 확인한다.
8. Start Command를 확인한다.
9. `/health`를 Health Check Path로 지정한다.
10. 비밀 환경변수를 Dashboard에 입력한다.
11. 배포를 시작한다.
12. Build 로그와 Runtime 로그를 확인한다.

### 배포 로그 분석 AI 프롬프트

배포에 실패했을 때 로그에서 키와 토큰을 제거한 뒤 사용한다.

```text
다음은 비밀값을 제거한 Render 배포 로그야.
원인을 build, import, dependency, port binding, health check, runtime 설정으로 분류해 줘.
가장 가능성 높은 원인부터 최소 수정안을 제시해 줘.
아직 코드는 수정하지 마.

<정제된 로그>
```

### 주의

- 원본 로그에 키가 있다면 AI 대화에 붙여 넣지 않는다.
- 실패 원인이 환경변수 누락이면 코드를 하드코딩하지 않는다.
- 502가 발생하면 먼저 `0.0.0.0`, `$PORT`, 프로세스 종료 로그를 본다.

---

## Stage 20. 배포 스모크 테스트

담당: E, 기능 확인: B·C·D  
예상 시간: 1시간

### 실행 순서

| 순서 | 요청 | 예상 결과 |
|---:|---|---|
| 1 | `GET /health` | 200 |
| 2 | `GET /docs` | Swagger 화면 |
| 3 | `GET /products` | 200, 목록 |
| 4 | `POST /products` | 201, 생성 상품 |
| 5 | `GET /products/{id}` | 200, 동일 상품 |
| 6 | `PUT /products/{id}` | 200, 수정 결과 |
| 7 | `DELETE /products/{id}` | 200, 삭제 결과 |
| 8 | 삭제한 ID 조회 | 404 |
| 9 | `POST /chat/gemini` | 200, 답변 |
| 10 | 빈 질문 | 422, 공통 오류 |

### AI 결과 분석 프롬프트

```text
다음 배포 스모크 테스트 결과를 분석해 줘.
API 계약과 다른 항목을 배포 차단 여부와 함께 표로 정리해 줘.
실제 키와 전체 사용자 질문은 포함하지 않았어.

<상태 코드와 정제된 응답>
```

### 완료 조건

- [ ] 전체 스모크 테스트 통과
- [ ] 생성한 테스트 상품 정리
- [ ] 로그 비밀값 없음
- [ ] 배포 URL과 SHA 기록

---

## Stage 21. 최종 코드 리뷰와 기능 동결

담당: 전원  
예상 시간: 45분

### AI 프롬프트

```text
최종 배포 버전을 읽기 전용으로 리뷰해 줘.

평가 기준:
1. 코드의 일관성
2. Argument와 return 타입의 일관성
3. 예외 처리
4. 공통 모듈 사용
5. 명명 규칙
6. 주석과 실제 동작의 일치
7. 테스트 신뢰성
8. 배포 설정
9. 보안

각 기준을 100점 기준으로 평가하고, 치명적 또는 높은 문제만 먼저 알려 줘.
기능 동결 상태이므로 단순 취향이나 대규모 리팩터링은 제안하지 마.
```

### 기능 동결 규칙

- 새로운 기능 추가 금지
- API 경로 변경 금지
- DB 컬럼 변경 금지
- 대규모 포맷 금지
- 배포 차단 결함만 수정
- 수정 후 전체 테스트와 스모크 테스트 재실행

---

## 10. 자주 사용하는 문제 해결 프롬프트

## 10.1. 테스트 실패

```text
다음 테스트 실패를 분석해 줘.

규칙:
- 먼저 실패 원인과 재현 경로를 설명한다.
- 테스트가 잘못된 경우와 제품 코드가 잘못된 경우를 구분한다.
- 실패 테스트를 삭제·skip·약화하지 않는다.
- 최소 수정 파일을 제시한다.
- 승인 전에는 수정하지 않는다.

<테스트 출력>
```

## 10.2. 422 오류

```text
이 FastAPI 요청이 422를 반환하는 이유를 요청 JSON, Pydantic 스키마,
라우터 함수 인자 기준으로 비교해 줘.
필드별 예상 타입과 위반 규칙을 알려 줘.
검증을 임의로 완화하지 마.
```

## 10.3. Supabase 401 또는 403

```text
Supabase 요청의 401/403 원인을 분석해 줘.
키의 실제 값은 제공하지 않을 거야.

확인 순서:
- 환경변수 이름과 공백
- publishable/anon과 service-role/secret 키 구분
- Authorization 헤더 역할
- 테이블 GRANT
- RLS 활성화와 정책
- 서버 Client에 사용자 세션이 섞였는지

코드에 키를 하드코딩하는 해결책은 제안하지 마.
```

## 10.4. Gemini 오류

```text
Gemini 호출 실패를 설정, 인증, 모델명, 네트워크, SDK 응답,
빈 response.text로 나누어 분석해 줘.
키와 사용자 질문을 로그에 남기지 않는 해결책만 제안해 줘.
```

## 10.5. Render 빌드 실패

```text
비밀값을 제거한 Render 빌드 로그를 분석해 줘.
Python 3.12.7, requirements, app.main:app import, 빌드 명령을 순서대로 확인해 줘.
가장 작은 수정으로 해결하는 계획을 먼저 제시해 줘.
```

## 10.6. Render 502

```text
Render의 502 원인을 분석해 줘.
다음 항목을 우선 확인해 줘.

- uvicorn app.main:app
- --host 0.0.0.0
- --port $PORT
- 프로세스 시작 후 즉시 종료 여부
- 필수 환경변수 누락
- /health 응답

코드를 수정하기 전에 확인 명령과 예상 결과를 알려 줘.
```

## 10.7. 타입 불일치

```text
이 함수의 타입 흐름을 요청 스키마 → 라우터 → 서비스 → 외부 응답 → 공개 응답 순서로 추적해 줘.
Optional, None, list, datetime 변환에서 불일치가 있는지 알려 줘.
Any로 회피하지 말고 구체적인 타입 수정안을 제시해 줘.
```

## 10.8. 코드 리뷰 후 최소 수정

```text
리뷰에서 발견된 다음 문제 중 높은 우선순위만 최소 범위로 수정해 줘.
관련 없는 이름 변경, 전체 포맷, 대규모 리팩터링은 하지 마.
수정 후 관련 테스트와 전체 테스트를 실행해 줘.

<발견 사항>
```

---

## 11. AI 결과 검토 체크리스트

AI가 작업을 완료했다고 말해도 사람이 다음을 확인한다.

### 코드

- [ ] 요청 범위 밖 파일을 수정하지 않았는가?
- [ ] 기존 사용자 변경을 덮어쓰지 않았는가?
- [ ] 함수 인자와 반환 타입이 명확한가?
- [ ] `Any`로 문제를 숨기지 않았는가?
- [ ] 라우터와 서비스 책임이 분리되어 있는가?
- [ ] `None` 가능성이 타입과 코드에 반영되어 있는가?
- [ ] 사용하지 않는 import가 없는가?

### 예외

- [ ] 외부 SDK 오류가 그대로 노출되지 않는가?
- [ ] 404, 422, 500, 502, 503이 정책과 일치하는가?
- [ ] 모든 예외를 광범위한 `except Exception`으로 삼키지 않는가?
- [ ] 오류 응답에 키, URL, stack trace가 없는가?

### DB

- [ ] UPDATE와 DELETE에 ID 조건이 있는가?
- [ ] `price >= 1`이 DB와 Pydantic에서 같은가?
- [ ] `TIMESTAMPTZ`를 사용하는가?
- [ ] RLS가 활성화되어 있는가?
- [ ] 샘플 SQL을 여러 번 실행할 수 있는가?

### 테스트

- [ ] 실제 외부 API를 호출하지 않는가?
- [ ] mock이 테스트 대상 로직 전체를 우회하지 않는가?
- [ ] 상태 코드뿐 아니라 응답 데이터도 검증하는가?
- [ ] 실패와 경계값 테스트가 있는가?
- [ ] 기존 테스트를 삭제하거나 약화하지 않았는가?

### 보안

- [ ] 실제 키가 코드와 문서에 없는가?
- [ ] `.env`가 Git에서 제외되는가?
- [ ] `.env.example`은 자리표시자만 가지는가?
- [ ] service-role/secret 키가 프론트엔드로 전달되지 않는가?
- [ ] 질문과 사용자 ID 원문을 로그에 남기지 않는가?

---

## 12. 단계별 진행 기록 템플릿

각 Stage가 끝날 때 아래 양식을 복사해 기록한다.

```markdown
## Stage N 진행 기록

- 작업명:
- 담당자:
- 시작 시각:
- 종료 시각:
- 작업 브랜치:
- 기준 커밋:

### 목표

-

### AI에게 요청한 내용

-

### 변경 파일

-

### 테스트 결과

- compileall:
- pytest:
- ruff:
- 수동 확인:

### 리뷰 결과

- 높은 문제:
- 중간 문제:
- 낮은 문제:

### 남은 작업과 위험

-

### 완료 여부

- [ ] 완료 조건 충족
- [ ] PR 리뷰 완료
- [ ] develop 병합 완료
```

---

## 13. 3일 진행 현황판

### Day 1

| Stage | 작업 | 담당 | 상태 | 차단 사항 |
|---:|---|---|---|---|
| 0 | 저장소 안전 점검 | A, E | 대기 | |
| 1 | Python 3.12.7 고정 | A | 대기 | |
| 2 | API·데이터 계약 | 전원 | 대기 | |
| 3 | Supabase SQL | B | 대기 | |
| 4 | 공통 설정 | A | 대기 | |
| 5 | Pydantic 스키마 | C, D | 대기 | |
| 6 | 공통 응답·예외 | D, A | 대기 | |
| 7 | Day 1 통합 | A, E | 대기 | |

### Day 2

| Stage | 작업 | 담당 | 상태 | 차단 사항 |
|---:|---|---|---|---|
| 8 | Supabase Client | B | 대기 | |
| 9 | 상품 CRUD 서비스 | B | 대기 | |
| 10 | 상품 라우터 | D | 대기 | |
| 11 | Gemini 서비스 | C | 대기 | |
| 12 | 채팅 라우터 | C | 대기 | |
| 13 | 테스트 보강 | E | 대기 | |
| 14 | Day 2 통합 리뷰 | A, 전원 | 대기 | |

### Day 3

| Stage | 작업 | 담당 | 상태 | 차단 사항 |
|---:|---|---|---|---|
| 15 | 헬스체크 | A, E | 대기 | |
| 16 | Render 설정 | A, E | 대기 | |
| 17 | README | E | 대기 | |
| 18 | 배포 전 감사 | 전원 | 대기 | |
| 19 | Render 배포 | A, E | 대기 | |
| 20 | 스모크 테스트 | B, C, D, E | 대기 | |
| 21 | 최종 리뷰·동결 | 전원 | 대기 | |

상태 값은 `대기`, `진행 중`, `리뷰 중`, `완료`, `차단` 중 하나만 사용한다.

---

## 14. 일정 지연 시 바이브 코딩 대응

### AI에게 우선순위 재정렬 요청

```text
현재 남은 시간은 <시간>이고 완료된 Stage는 <목록>, 미완료 Stage는 <목록>이야.
dev_plan.md의 P0/P1/P2 기준으로 남은 작업을 재정렬해 줘.

조건:
- 보안, 상품 CRUD, Gemini 오류 처리, 핵심 테스트, /health, Render 배포는 유지
- 페이지네이션, 검색, 고급 로깅, 대규모 리팩터링은 제외 가능
- 각 작업의 의존성과 예상 최소 시간을 표시
- 코드는 수정하지 마
```

### 절대 축소하지 않는 범위

- 비밀키 제거와 재발급
- DB 제약과 RLS
- 상품 CRUD
- Gemini 정상·실패 처리
- 공통 오류 응답
- 핵심 자동 테스트
- `/health`
- Render 시작 명령과 환경변수

### 먼저 제외하는 범위

- 검색
- 페이지네이션
- 요청 ID
- 고급 구조화 로그
- `/ready`
- API 하위 호환 경로
- 미관 목적 리팩터링

---

## 15. 최종 인수인계 프롬프트

프로젝트가 완료되면 다음 프롬프트로 최종 문서를 점검한다.

```text
현재 프로젝트를 새 팀원에게 인수인계한다고 가정하고 다음을 정리해 줘.

1. 아키텍처와 요청 흐름
2. 로컬 Python 3.12.7 실행 방법
3. 필요한 환경변수 이름과 용도
4. Supabase SQL 적용 방법
5. 전체 API 목록과 예시
6. 테스트 명령과 현재 결과
7. Render 설정과 배포 절차
8. 로그 확인과 장애 대응
9. 알려진 제한사항
10. 다음 개선 우선순위

실제 비밀값은 절대 출력하지 말고 README와 계획 문서의 실제 구현 일치 여부도 확인해 줘.
```

---

## 16. 최종 완료 기준

다음 항목이 모두 체크되면 바이브 코딩 작업을 종료한다.

### 기능

- [ ] Gemini 채팅 정상 응답
- [ ] 상품 생성
- [ ] 상품 목록과 정렬
- [ ] 상품 단건 조회
- [ ] 상품 수정
- [ ] 상품 삭제
- [ ] 데이터 없음 404
- [ ] 잘못된 입력 422

### 품질

- [ ] Python 3.12.7 실행
- [ ] 모든 공개 함수 타입 힌트
- [ ] 초보자용 docstring과 필요한 주석
- [ ] 공통 성공·실패 응답
- [ ] 외부 예외 안전 변환
- [ ] DB와 Pydantic 제약 일치
- [ ] 전체 자동 테스트 통과
- [ ] Ruff 검사 통과

### 보안

- [ ] 실제 키가 Git 추적 파일에 없음
- [ ] 노출된 키 폐기·재발급
- [ ] Supabase RLS 활성화
- [ ] 서버 전용 키가 Render Secret으로만 저장
- [ ] 로그에 키·질문·사용자 ID 원문 없음

### 배포

- [ ] Render Python 3.12.7
- [ ] `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- [ ] `/health` 200
- [ ] `/docs` 접근
- [ ] 배포 환경 상품 CRUD 스모크 테스트
- [ ] 배포 환경 Gemini 스모크 테스트
- [ ] 배포 커밋 SHA와 URL 기록

### 문서

- [ ] `pre_plan.md`와 구현 일치
- [ ] `dev_plan.md` 일정 결과 기록
- [ ] `vibe_coding.md` 진행 현황 갱신
- [ ] README 실행·API·배포 내용 최신화
- [ ] 알려진 제한사항과 후속 작업 기록

