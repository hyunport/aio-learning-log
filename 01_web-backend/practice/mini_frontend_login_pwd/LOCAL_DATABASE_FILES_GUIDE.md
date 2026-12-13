# 로컬 데이터베이스 전환 파일 설명서

## 1. 문서 목적

이 문서는 Supabase를 사용하던 Backend를 Docker 기반 로컬 PostgreSQL로
전환하면서 생성하거나 수정한 파일의 역할을 설명합니다.

현재 애플리케이션의 데이터 흐름은 다음과 같습니다.

```text
Frontend(Streamlit, 8501)
        |
        | HTTP 요청
        v
Backend(FastAPI, 8000)
        |
        | psycopg + 순수 SQL
        v
PostgreSQL(pgvector, 5433)
```

Frontend는 데이터베이스에 직접 접속하지 않습니다. 모든 데이터 처리는
Backend API를 통해 수행됩니다.

## 2. 새로 만든 파일

### `LOCAL_DATABASE_MIGRATION_PLAN.md`

Supabase에서 로컬 PostgreSQL로 전환하기 위한 전체 계획서입니다.

포함 내용:

- Docker PostgreSQL 실행 방법
- 환경 변수 설정 방법
- SQL 파일 구성
- Backend 전환 순서
- 인증 및 상품 기능 테스트 항목
- Supabase 의존성 제거 절차
- 완료 기준과 롤백 계획

이 파일은 실행 파일이 아니라 작업 과정과 기준을 설명하는 문서입니다.

### `LOCAL_DATABASE_FILES_GUIDE.md`

현재 읽고 있는 문서입니다. 전환 과정에서 만든 파일과 변경한 파일이 무엇을
의미하는지 설명합니다.

### `backend/app/core/database.py`

Backend와 로컬 PostgreSQL 사이의 공통 연결을 담당합니다.

주요 역할:

- `backend/.env` 파일 로딩
- `DATABASE_URL` 환경 변수 확인
- `psycopg`를 사용한 PostgreSQL 연결 생성
- SQL 조회 결과를 Python `dict` 형태로 반환
- 정상 처리 시 commit
- 예외 발생 시 rollback
- 작업 종료 시 연결 닫기

서비스 파일은 직접 접속 정보를 관리하지 않고 이 파일의
`get_connection()` 함수를 사용합니다.

### `backend/.env.example`

Backend 실행에 필요한 환경 변수의 예시 파일입니다.

```env
DATABASE_URL=postgresql://agent_user:agent_password@localhost:5433/agent_db
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
```

`.env.example`에는 설정 형식만 작성합니다. 실제 API 키나 운영 DB 비밀번호를
저장하면 안 됩니다.

실제 값은 Git에서 제외되는 `backend/.env`에 작성합니다.

### `backend_sql/01_extensions.sql`

현재 PostgreSQL 데이터베이스에서 `vector` 확장을 활성화합니다.

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

현재 `customers`, `products` 테이블에는 vector 컬럼이 없습니다. 이 확장은
나중에 `document_chunks` 및 벡터 검색 기능을 만들 수 있도록 준비한 것입니다.

### `backend_sql/02_create_tables.sql`

Backend에서 사용하는 테이블을 생성합니다.

생성 테이블:

- `customers`: 고객 계정과 해시 비밀번호 저장
- `products`: 상품명, 가격, 생성 시간 저장

`IF NOT EXISTS`를 사용하므로 테이블이 이미 존재하면 다시 만들지 않습니다.

### `backend_sql/03_seed_data.sql`

기능 확인과 수업 실습에 사용할 상품 초기 데이터 10건을 입력합니다.

`ON CONFLICT DO NOTHING`을 사용하므로 동일한 상품 ID가 있으면 중복으로
삽입하지 않습니다.

이 파일은 고객 데이터를 만들지 않습니다. 고객 데이터는 회원가입 API를 통해
생성합니다.

### `backend_sql/04_verify.sql`

DB 초기화 결과를 읽기 전용으로 확인합니다.

확인 항목:

- `vector` 확장 활성화 여부
- `customers`, `products` 테이블 존재 여부
- 고객 수
- 상품 수
- 저장된 상품 목록

### `frontend_sql/README.md`

Frontend가 SQL을 직접 사용하지 않는 이유를 설명하는 문서입니다.

SQL은 Backend의 책임이므로 실제 SQL 파일은 `backend_sql`에만 둡니다.
`frontend_sql`은 수업에서 Frontend와 Backend의 책임을 구분하기 위한 설명용
폴더입니다.

## 3. 수정한 파일

### `backend/app/services/auth_service.py`

기존 Supabase 테이블 호출을 `psycopg` 순수 SQL로 변경했습니다.

담당 기능:

- 회원가입
- 중복 ID 처리
- 로그인
- 고객 정보 조회
- 비밀번호 변경
- 로그아웃 응답

비밀번호는 평문이 아니라 기존 비밀번호 해시 함수를 사용해 저장합니다.

모든 SQL 값은 `%s` 바인딩 파라미터로 전달하여 SQL Injection 위험을 줄입니다.

### `backend/app/services/product_service.py`

기존 Supabase 상품 CRUD를 PostgreSQL 순수 SQL로 변경했습니다.

담당 기능:

- 상품 생성: `INSERT ... RETURNING`
- 상품 전체 조회: `SELECT`
- 상품 단건 조회: `SELECT ... WHERE`
- 상품 수정: `UPDATE ... RETURNING`
- 상품 삭제: `DELETE ... RETURNING`

기존 API가 기대하는 Pydantic 모델 형식은 유지했습니다.

### `backend/app/main.py`

FastAPI 애플리케이션의 API 설명을 현재 구조에 맞게 수정했습니다.

- Auth Router 등록
- Chat Router 등록
- Product Router 등록
- 상품 저장소 설명을 Supabase에서 로컬 PostgreSQL로 변경

API 주소와 Endpoint 경로는 변경하지 않았습니다.

### `backend/requirements.txt`

Supabase Python Client 대신 다음 의존성을 추가했습니다.

```text
psycopg[binary]==3.2.9
```

`psycopg`는 Python에서 PostgreSQL에 연결하고 순수 SQL을 실행하는
드라이버입니다. 이번 프로젝트에서는 SQLAlchemy와 같은 ORM을 사용하지
않습니다.

### `backend/.env`

로컬 PostgreSQL 접속 문자열을 추가했습니다.

```env
DATABASE_URL=postgresql://agent_user:agent_password@localhost:5433/agent_db
```

각 항목의 의미:

| 항목 | 의미 |
|---|---|
| `postgresql` | 사용하는 DB 종류 |
| `agent_user` | PostgreSQL 사용자 |
| `agent_password` | 로컬 교육용 비밀번호 |
| `localhost` | DB가 현재 컴퓨터에 있음 |
| `5433` | Windows에서 접근하는 DB 포트 |
| `agent_db` | 데이터베이스 이름 |

`backend/.env`는 실제 설정 파일이므로 다른 사람에게 그대로 전달하거나 Git에
커밋하지 않습니다.

### `backend/README.md`

Backend 설명을 현재 로컬 PostgreSQL 구조에 맞게 다시 작성했습니다.

포함 내용:

- 데이터 흐름
- 환경 변수 설정
- SQL 실행 순서
- Backend 설치와 실행
- 주요 API 목록
- 테스트 실행 방법

## 4. 제거한 파일

### `backend/app/core/supabase_client.py`

Supabase URL과 Service Role Key로 Supabase Client를 생성하던 파일입니다.

Backend가 로컬 PostgreSQL의 `database.py`를 사용하게 되어 더 이상 필요하지
않으므로 제거했습니다. 기존 Supabase 온라인 프로젝트 자체를 삭제하거나
변경한 것은 아닙니다.

### `backend/sql/customer.sql`

Supabase SQL Editor에서 `customers` 테이블을 만들던 기존 SQL입니다.

새로운 표준 위치인 `backend_sql/02_create_tables.sql`로 역할을 통합하여
제거했습니다.

### `backend/sql/product.sql`

Supabase SQL Editor에서 `products` 테이블과 초기 데이터를 만들던 기존
SQL입니다.

다음 파일로 역할을 분리하여 제거했습니다.

- 테이블 생성: `backend_sql/02_create_tables.sql`
- 초기 데이터: `backend_sql/03_seed_data.sql`

## 5. 변경하지 않은 주요 영역

### Frontend 코드

Frontend는 원래부터 DB에 직접 접속하지 않고 다음 Backend 주소를 호출합니다.

```text
http://127.0.0.1:8000
```

Backend API 경로와 응답 형식을 유지했기 때문에 Frontend의 DB 관련 코드를
변경할 필요가 없었습니다.

### Gemini 채팅

현재 채팅 기능은 Docker의 Ollama가 아니라 외부 Gemini API를 사용합니다.

```text
POST /chat/gemini -> Google Gemini API
```

이번 작업은 Supabase DB 교체가 범위였으므로 채팅 제공자는 변경하지 않았습니다.

### Redis

`aidevs-redis` 컨테이너는 실행 중이지만 현재 프로젝트 코드에서는 사용하지
않습니다. 캐시, 세션, 대화 기록 등의 기능을 추가할 때 별도로 연결할 수
있습니다.

### Ollama

`aidevs-ollama` 컨테이너도 실행 중이지만 현재 프로젝트 코드에서는 사용하지
않습니다. Gemini를 로컬 AI 모델로 교체할 경우 별도 연동 작업이 필요합니다.

## 6. 파일 실행 순서

DB를 처음 만드는 경우 SQL 파일은 다음 순서로 실행합니다.

```text
01_extensions.sql
        ↓
02_create_tables.sql
        ↓
03_seed_data.sql
        ↓
04_verify.sql
```

그다음 Backend와 Frontend를 실행합니다.

```text
1. Docker PostgreSQL 실행
2. Backend 실행(8000)
3. Frontend 실행(8501)
```

## 7. 현재 상태 요약

```text
Docker
├─ aidevs-pgvector : 현재 프로젝트에서 사용
├─ aidevs-ollama   : 실행 중이지만 미사용
└─ aidevs-redis    : 실행 중이지만 미사용

Application
├─ frontend        : Streamlit
├─ backend         : FastAPI
└─ database        : PostgreSQL 16 + pgvector
```

현재 구현 범위에서는 `customers`와 `products` 테이블만 애플리케이션에서
사용합니다. `document_chunks`와 실제 벡터 검색 기능은 아직 구현하지 않았습니다.
