# Supabase·PostgreSQL·Redis의 역할

## Supabase 소개

### Supabase란 무엇인가요?

Supabase는 PostgreSQL 데이터베이스, 인증(Auth), 파일 저장소(Storage), API 기능을 한곳에서 제공하는 백엔드 플랫폼입니다.

초보자 입장에서는 다음처럼 이해하면 됩니다.

```text
직접 DB 서버를 설치하지 않고도
웹 브라우저에서 PostgreSQL 데이터베이스를 만들고
Python/FastAPI 코드에서 바로 연결할 수 있게 해주는 서비스
```

이 과정에서 Supabase를 사용하는 이유는 다음과 같습니다.

| 이유 | 설명 |
| --- | --- |
| 설치 부담 감소 | 초반에는 로컬 PostgreSQL 설치보다 API와 DB 연동 흐름을 먼저 이해합니다. |
| 실제 서비스 구조와 유사 | 사용자, 대화 이력, 서비스 로그를 관리형 DB에 저장하는 구조를 익힙니다. |
| 인증 학습 가능 | Supabase Auth로 회원가입/로그인과 사용자별 데이터 접근 개념을 배웁니다. |
| SQL과 API를 함께 학습 | SQL Editor, Table Editor, Python client, FastAPI endpoint를 함께 연결합니다. |

나중에는 실제 노트북에 Docker와 PostgreSQL/Redis를 설치해서 운영하는 방식도 배웁니다. 하지만 이 과정의 01~06 구간에서는 Supabase와 Upstash Redis를 이용해 백엔드 데이터 흐름을 먼저 익힙니다.

## DB와 Redis 역할

### 이 과정에서 사용하는 기준

```text
주 DB: Supabase managed PostgreSQL
인증: Supabase Auth
접근 제어: Supabase Auth/JWT를 먼저 이해하고, RLS는 이후 사용자별 데이터 접근 제어로 확장
로그/대화 이력: Supabase table
임시 캐시/TTL: Upstash Redis
요청 제한/세션/cache-aside: 뒤 과정에서 확장
```

### Supabase와 Upstash Redis의 역할

```text
Supabase
-> 오래 보관할 데이터
-> 사용자 정보, 대화 이력, 서비스 로그, 피드백

Upstash Redis
-> 짧게 보관할 임시 데이터
-> TTL 기반 캐시
-> 중복 요청 방지, 요청 횟수 제한, 임시 세션 상태는 뒤 과정에서 확장
```

### 이 과정에서 하지 않는 것

아래 내용은 멀티 에이전트 운영 과정에서 본격적으로 다룹니다.

```text
Docker로 PostgreSQL 직접 실행
Docker로 Redis 직접 실행
Docker Compose 기반 여러 서비스 운영
AWS 배포
운영 모니터링
Auto Healing
```

## 백엔드에서의 역할 분리

### 처음에는 단순하게 시작

초반 실습에서는 `main.py` 안에 endpoint, Pydantic model, Supabase 호출 코드를 함께 작성해도 됩니다.

```text
main.py
```

이 방식은 파일이 적어서 흐름을 보기 쉽습니다.

### 프로젝트가 커질 때 분리하는 구조

기능이 많아지면 아래처럼 역할을 나누는 것이 좋습니다.


```text
app
├─ main.py
├─ settings.py
├─ database.py
├─ schemas.py
├─ repositories
│  └─ notes_repository.py
└─ services
   └─ notes_service.py
```

### 역할

| 파일 또는 폴더 | 역할 |
|---|---|
| `main.py` | FastAPI 앱 생성과 라우팅 |
| `settings.py` | `.env` 환경변수 읽기 |
| `database.py` | Supabase client 생성 |
| `schemas.py` | 요청/응답 Pydantic 모델 |
| `repositories` | Supabase table 호출 |
| `services` | 서비스 규칙과 비즈니스 로직 |

### 현재 과정에서의 기준

FastAPI와 Supabase 연결 단원에서는 먼저 단일 `main.py` 중심으로 흐름을 익힙니다.

이후 미니 프로젝트나 최종 프로젝트로 확장할 때는 역할별 분리를 적용할 수 있습니다.

### Supabase 호출 위치

Supabase table을 직접 호출하는 코드는 endpoint 안에 계속 늘어놓기보다, 프로젝트가 커지면 repository 함수로 분리하는 것이 좋습니다.

```python
def create_note(title: str, content: str) -> dict:
    return (
        supabase.table("learning_notes")
        .insert({"title": title, "content": content})
        .execute()
        .data[0]
    )
```

endpoint는 요청과 응답 흐름을 담당하고, repository는 데이터 저장소 호출을 담당하게 나누면 코드를 읽기 쉬워집니다.
