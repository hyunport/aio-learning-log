# Supabase에서 로컬 PostgreSQL(pgvector)로 전환 계획

## 1. 목적

현재 Backend에서 사용하는 Supabase 데이터베이스를 Docker 환경의 로컬 PostgreSQL 16(pgvector)로 변경한다.

Frontend는 데이터베이스에 직접 연결하지 않고 기존과 동일하게 FastAPI Backend API만 호출한다.

```text
Frontend(Streamlit)
        |
        | HTTP API
        v
Backend(FastAPI)
        |
        | SQLAlchemy + psycopg
        v
Docker PostgreSQL 16(pgvector)
```

## 2. 작업 대상

### Frontend

- Backend API 주소 설정 확인
- 회원가입, 로그인, 내 정보, 비밀번호 변경 기능 확인
- Backend 또는 DB 연결 실패 시 오류 메시지 확인
- 데이터베이스에 직접 연결하는 코드는 추가하지 않는다.

### Backend

- Supabase Client를 SQLAlchemy 기반 PostgreSQL 연결로 교체
- 고객 및 상품 CRUD를 로컬 DB 쿼리로 변경
- 트랜잭션과 데이터베이스 예외 처리 추가
- Supabase 관련 환경 변수와 의존성 제거

### SQL

- `backend_sql`: Backend가 사용하는 테이블, 초기 데이터, 검증 SQL 관리
- `frontend_sql`: Frontend가 DB에 직접 접근하지 않으므로 원칙적으로 SQL을 두지 않는다. 교육 과정상 폴더가 필요하다면 역할을 설명하는 `README.md`만 둔다.

## 3. 목표 폴더 구조

```text
mini_frontend_login_pwd/
├─ frontend/
│  ├─ app.py
│  ├─ app_pages/
│  ├─ clients/
│  └─ core/
├─ backend/
│  ├─ app/
│  │  ├─ core/
│  │  │  ├─ database.py
│  │  │  └─ password.py
│  │  ├─ models/
│  │  ├─ repositories/
│  │  ├─ routers/
│  │  ├─ schemas/
│  │  └─ services/
│  ├─ tests/
│  └─ requirements.txt
├─ frontend_sql/
│  └─ README.md
├─ backend_sql/
│  ├─ 01_extensions.sql
│  ├─ 02_create_tables.sql
│  ├─ 03_seed_data.sql
│  └─ 04_verify.sql
├─ .env.example
└─ LOCAL_DATABASE_MIGRATION_PLAN.md
```

## 4. 로컬 데이터베이스 구동 가이드

본 프로젝트는 Docker 환경의 PostgreSQL 16(pgvector)을 사용한다.

### 4.1 사전 확인

```powershell
docker --version
docker info
```

Docker Desktop이 실행 중이어야 한다.

### 4.2 Docker 컨테이너 실행

```powershell
docker run -d `
  --name aidevs-pgvector `
  -p 5433:5432 `
  -e POSTGRES_DB=agent_db `
  -e POSTGRES_USER=agent_user `
  -e POSTGRES_PASSWORD=agent_password `
  -v aidevs-pgvector-data:/var/lib/postgresql/data `
  pgvector/pgvector:pg16
```

### 4.3 접속 정보

| 항목 | 값 |
|---|---|
| Host | `localhost` |
| 외부 Port | `5433` |
| 컨테이너 Port | `5432` |
| Database | `agent_db` |
| User | `agent_user` |
| Password | `agent_password` |
| Container | `aidevs-pgvector` |
| Volume | `aidevs-pgvector-data` |

> 위 비밀번호는 로컬 교육 환경용이다. 운영 환경에서는 강한 비밀번호를 비밀 관리 도구로 관리한다.

### 4.4 컨테이너 상태 확인

```powershell
docker ps --filter "name=aidevs-pgvector"
docker logs aidevs-pgvector
```

### 4.5 컨테이너 시작 및 중지

최초 `docker run` 이후에는 컨테이너를 다시 생성하지 않고 다음 명령을 사용한다.

```powershell
docker stop aidevs-pgvector
docker start aidevs-pgvector
```

데이터는 `aidevs-pgvector-data` 볼륨에 유지된다.

## 5. 단계별 전환 계획

### 1단계: 현재 기능 기준선 확인

- [ ] Backend와 Frontend를 기존 방식으로 실행한다.
- [ ] 회원가입, 로그인, 로그아웃 기능을 확인한다.
- [ ] 내 정보 조회와 비밀번호 변경을 확인한다.
- [ ] 상품 생성, 조회, 수정, 삭제를 확인한다.
- [ ] 현재 API 요청 및 응답 형식을 기록한다.
- [ ] 현재 테스트 실행 결과를 기록한다.

현재 확인된 주요 Supabase 사용 파일은 다음과 같다.

- `backend/app/core/supabase_client.py`
- `backend/app/services/auth_service.py`
- `backend/app/services/product_service.py`
- `backend/requirements.txt`
- `backend/sql/customer.sql`
- `backend/sql/product.sql`

### 2단계: 로컬 PostgreSQL 실행

- [ ] Docker Desktop을 실행한다.
- [ ] `pgvector/pgvector:pg16` 이미지로 컨테이너를 생성한다.
- [ ] 호스트의 `5433` 포트가 다른 프로그램에서 사용 중인지 확인한다.
- [ ] 컨테이너가 `Up` 상태인지 확인한다.
- [ ] PostgreSQL 접속이 가능한지 확인한다.

컨테이너 내부에서 접속하는 예시는 다음과 같다.

```powershell
docker exec -it aidevs-pgvector psql -U agent_user -d agent_db
```

### 3단계: 환경 변수 변경

프로젝트의 실제 `.env`에는 다음 값을 설정한다.

```env
DATABASE_URL=postgresql+psycopg://agent_user:agent_password@localhost:5433/agent_db
```

`.env.example`에는 개발자가 필요한 환경 변수의 형식만 제공한다.

```env
DATABASE_URL=postgresql+psycopg://DB_USER:DB_PASSWORD@localhost:5433/DB_NAME
```

보안 원칙:

- [ ] 실제 `.env`를 Git에 커밋하지 않는다.
- [ ] 코드에 접속 비밀번호를 직접 작성하지 않는다.
- [ ] API 응답이나 로그에 접속 문자열 전체를 노출하지 않는다.
- [ ] 운영 환경에서는 예제 계정과 비밀번호를 사용하지 않는다.

### 4단계: SQL 파일 구성

기존 `backend/sql/customer.sql`과 `backend/sql/product.sql`을 검토하여 `backend_sql`에 실행 순서별로 정리한다.

#### `01_extensions.sql`

pgvector 확장을 활성화한다. 현재 고객 및 상품 기능에서 벡터 컬럼을 사용하지 않더라도 이후 벡터 기능을 사용할 수 있도록 준비한다.

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

#### `02_create_tables.sql`

- `customers` 테이블 생성
- `products` 테이블 생성
- 기본키, NOT NULL, CHECK 제약조건 정의
- 날짜 및 시간 타입을 PostgreSQL 기준으로 통일

권장 사항:

- `customers.id`: 기본키
- `customers.pwd`: 해시된 비밀번호만 저장
- `products.id`: 기본키
- `products.price`: 0 이상의 정수
- `products.created_at`: 시간대가 필요한 경우 `TIMESTAMPTZ` 사용

#### `03_seed_data.sql`

- 상품 샘플 데이터 입력
- 재실행 시 중복 오류가 발생하지 않도록 `ON CONFLICT DO NOTHING` 적용
- 한글 데이터가 UTF-8로 정상 저장되는지 확인

#### `04_verify.sql`

```sql
SELECT extname FROM pg_extension WHERE extname = 'vector';
SELECT * FROM customers ORDER BY id;
SELECT * FROM products ORDER BY created_at;
```

SQL 실행 예시:

```powershell
Get-Content .\backend_sql\01_extensions.sql | docker exec -i aidevs-pgvector psql -U agent_user -d agent_db
Get-Content .\backend_sql\02_create_tables.sql | docker exec -i aidevs-pgvector psql -U agent_user -d agent_db
Get-Content .\backend_sql\03_seed_data.sql | docker exec -i aidevs-pgvector psql -U agent_user -d agent_db
Get-Content .\backend_sql\04_verify.sql | docker exec -i aidevs-pgvector psql -U agent_user -d agent_db
```

### 5단계: Backend 패키지 변경

Backend에 다음 패키지를 추가한다.

```text
SQLAlchemy
psycopg[binary]
```

전환이 완료된 후 다음 패키지를 제거한다.

```text
supabase
```

패키지 버전은 프로젝트 Python 버전과 기존 의존성의 호환성을 확인한 뒤 고정한다.

### 6단계: 공통 DB 연결 모듈 작성

`backend/app/core/database.py`를 만들고 다음 책임을 부여한다.

- `.env`에서 `DATABASE_URL` 읽기
- 값이 없을 때 명확한 설정 오류 발생
- SQLAlchemy Engine 생성
- Session Factory 생성
- FastAPI 요청 단위 DB Session 제공
- 요청 종료 시 Session 닫기
- 연결 비밀번호가 오류 메시지에 노출되지 않도록 처리

권장 연결 흐름:

```text
Router -> Service -> Repository -> SQLAlchemy Session -> PostgreSQL
```

작은 프로젝트에서는 Service에서 Session을 직접 사용할 수 있지만, SQL과 업무 규칙을 분리하기 위해 Repository 계층을 권장한다.

### 7단계: 고객 및 인증 기능 전환

`backend/app/services/auth_service.py`의 Supabase 호출을 로컬 DB 처리로 변경한다.

- [ ] ID로 고객 조회
- [ ] 회원가입 전 중복 ID 확인
- [ ] 고객 데이터 INSERT
- [ ] 로그인 시 해시 비밀번호 검증
- [ ] 내 정보 조회
- [ ] 비밀번호 UPDATE
- [ ] 변경 성공 시 commit
- [ ] 실패 시 rollback
- [ ] 기본키 중복 오류를 HTTP 409로 변환

비밀번호 정책:

- 평문 비밀번호를 DB에 저장하지 않는다.
- 기존 `hash_password`, `verify_password`를 유지한다.
- 고객 조회 결과를 응답할 때 `pwd`를 포함하지 않는다.

### 8단계: 상품 CRUD 전환

`backend/app/services/product_service.py`의 Supabase 호출을 로컬 DB 처리로 변경한다.

- [ ] 상품 생성
- [ ] 상품 전체 조회
- [ ] 상품 단건 조회
- [ ] 상품 수정
- [ ] 상품 삭제
- [ ] 없는 상품에 대한 처리
- [ ] 음수 가격 저장 차단
- [ ] 생성 시간대 처리 확인

SQL을 직접 작성하는 경우 문자열 조합을 사용하지 않고 반드시 바인딩 파라미터를 사용한다.

### 9단계: Frontend 연동 확인

Frontend는 DB에 직접 연결하지 않고 기존 FastAPI API를 호출한다.

현재 Backend 기본 주소는 다음과 같다.

```text
http://127.0.0.1:8000
```

확인 항목:

- [ ] Backend URL을 환경 변수로 관리할지 결정한다.
- [ ] 기존 Endpoint 경로를 유지한다.
- [ ] 기존 JSON 요청 및 응답 형식을 유지한다.
- [ ] 회원가입 후 로컬 DB에 고객이 저장되는지 확인한다.
- [ ] 로그인과 비밀번호 변경이 정상 동작하는지 확인한다.
- [ ] Backend 중단 시 사용자가 이해할 수 있는 오류를 표시한다.
- [ ] DB 중단 시 Backend가 적절한 오류를 반환하는지 확인한다.

### 10단계: 테스트

#### 데이터베이스 테스트

- [ ] 정상 연결
- [ ] 잘못된 접속 정보 처리
- [ ] 컨테이너 중단 상태 처리
- [ ] 테이블 생성 SQL 반복 실행
- [ ] 한글 저장 및 조회
- [ ] 컨테이너 재시작 후 데이터 유지

#### 인증 테스트

- [ ] 회원가입 성공
- [ ] 중복 ID 가입 실패
- [ ] 로그인 성공
- [ ] 존재하지 않는 ID 로그인 실패
- [ ] 잘못된 비밀번호 로그인 실패
- [ ] 비밀번호 변경 성공
- [ ] 현재 비밀번호와 같은 값으로 변경 시 실패
- [ ] 변경 후 이전 비밀번호 로그인 실패
- [ ] API 응답에 비밀번호가 노출되지 않음

#### 상품 테스트

- [ ] 상품 생성
- [ ] 전체 조회
- [ ] 단건 조회
- [ ] 수정
- [ ] 삭제
- [ ] 없는 상품 조회
- [ ] 음수 가격 저장 실패

### 11단계: Supabase 의존성 제거

로컬 DB의 전체 기능이 검증된 후 수행한다.

- [ ] `supabase_client.py`를 사용하는 import 제거
- [ ] `supabase` 패키지 제거
- [ ] `SUPABASE_URL` 제거
- [ ] `SUPABASE_SERVICE_ROLE_KEY` 제거
- [ ] README의 Supabase 안내를 로컬 PostgreSQL 안내로 변경
- [ ] SQL 파일의 `Supabase SQL Editor` 설명 제거
- [ ] 프로젝트 전체에서 `supabase` 문자열을 검색하여 잔여 참조 확인
- [ ] 전체 테스트 재실행

## 6. 예외 처리 기준

| 상황 | 권장 HTTP 상태 |
|---|---:|
| 로그인 정보 불일치 | 401 |
| 데이터 없음 | 404 |
| 고객 ID 중복 | 409 |
| 잘못된 입력값 | 400 또는 422 |
| DB 연결 및 예상하지 못한 DB 오류 | 500 |

내부 로그에는 원인 분석에 필요한 내용을 남기되, API 응답에는 SQL 문장, 비밀번호, 전체 접속 문자열을 노출하지 않는다.

## 7. 롤백 계획

전환 중 문제가 발생할 경우를 대비한다.

- Supabase 연결 코드는 로컬 DB 기능 검증 전까지 즉시 삭제하지 않는다.
- DB 구현은 별도 모듈과 작은 단위로 교체한다.
- API Endpoint와 Schema는 가능한 한 변경하지 않는다.
- 단계별로 테스트하여 문제가 발생한 변경 범위를 좁힌다.
- 로컬 DB 볼륨 삭제는 데이터가 모두 제거되는 작업이므로 별도 확인 없이 수행하지 않는다.

## 8. 최종 완료 기준

- [ ] PostgreSQL 16(pgvector) 컨테이너가 정상 실행된다.
- [ ] `vector` 확장이 활성화되어 있다.
- [ ] SQL 파일로 테이블과 초기 데이터를 생성할 수 있다.
- [ ] Backend가 `DATABASE_URL`로 로컬 PostgreSQL에 연결된다.
- [ ] Backend 코드에서 Supabase Client를 사용하지 않는다.
- [ ] 회원가입, 로그인, 내 정보, 비밀번호 변경이 정상 동작한다.
- [ ] 상품 CRUD가 정상 동작한다.
- [ ] Frontend가 기존 API 방식으로 모든 기능을 사용할 수 있다.
- [ ] 테스트가 통과한다.
- [ ] 컨테이너 재시작 후 데이터가 유지된다.
- [ ] 실제 비밀 정보가 Git에 포함되지 않는다.
- [ ] 설치, 실행, 테스트 방법이 README에 반영되어 있다.

## 9. 권장 작업 순서 요약

```text
1. 기존 기능 확인
2. Docker PostgreSQL 실행
3. 환경 변수 설정
4. backend_sql 작성 및 실행
5. SQLAlchemy/psycopg 설치
6. database.py 작성
7. 인증 기능 전환
8. 상품 CRUD 전환
9. Frontend 연동 확인
10. 전체 테스트
11. Supabase 의존성 제거
12. README 정리
```
