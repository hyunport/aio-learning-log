# 로컬 Docker와 관리형 Cloud 선택·배포 연결

## 로컬과 Cloud 비교

이 실습을 마친 뒤 모든 프로젝트를 Docker와 AWS로 운영해야 하는 것은 아닙니다.
목적·시간·비용·운영 경험에 따라 각자 경로를 선택합니다.

### 같은 역할의 대응 관계

| 이번 로컬 실습 | 관리형 Cloud 예시 |
| --- | --- |
| PostgreSQL Container | Supabase PostgreSQL |
| Redis Container | Upstash Redis |
| FastAPI Container | Render 등의 Backend 서비스 |
| Streamlit Container | Streamlit Community Cloud |
| `.env` | 각 플랫폼의 Secret·환경 변수 설정 |
| EC2와 Compose 직접 운영 | 플랫폼이 Runtime과 배포 일부 관리 |

09에서 다루는 AWS 운영형 경로는 다음과 대응합니다.

| Local Compose | AWS 운영형 구성 |
| --- | --- |
| Application Image | ECR |
| FastAPI API | ECS Service + ALB |
| Queue Worker | 별도 ECS Service |
| PostgreSQL | RDS PostgreSQL |
| Redis | ElastiCache for Redis |
| `.env` Secret | Secrets Manager |
| 구조화 Log | CloudWatch Logs |

Supabase는 각 Project에 PostgreSQL Database를 제공하고, Upstash는 Redis 호환
Database 접속 정보를 제공합니다. 애플리케이션의 Repository 계약을 유지하면 URL과
TLS 설정을 바꾸는 방식으로 이전할 수 있습니다.

### Docker Compose가 적합한 경우

- Container·Network·Volume을 직접 배우고 싶음
- 로컬에서 여러 서비스를 동일하게 재현해야 함
- 팀이 Docker 운영과 장애 대응을 맡을 수 있음
- 서비스 버전과 실행 환경을 직접 통제하고 싶음

### 관리형 Cloud가 적합한 경우

- 수업·Prototype을 빠르게 공개해야 함
- Database 백업·가용성·업데이트 운영 부담을 줄이고 싶음
- Container와 서버 운영보다 애플리케이션 기능에 집중하고 싶음
- 이전 과정에서 Supabase·Upstash·Render·Streamlit Cloud에 익숙함

### 혼합해도 됩니다

```text
로컬 개발: Docker Compose PostgreSQL + Redis
배포: Supabase + Upstash + Render + Streamlit Community Cloud
```

또는 다음처럼 일부만 관리형으로 바꿀 수 있습니다.

```text
EC2 Docker Compose Frontend + Backend
→ Supabase PostgreSQL
→ Upstash Redis
```

중요한 것은 제품 이름이 아니라 역할입니다.

```text
현재 Session은 어디에 저장하는가?
영구 이력은 어디에 저장하는가?
Secret은 누가 관리하는가?
장애와 백업은 누가 책임지는가?
예상 비용과 정리 방법을 알고 있는가?
```

### 선택 체크리스트

| 질문 | 그렇다 | 추천 방향 |
| --- | --- | --- |
| Docker 자체가 학습 목표인가? | 예 | Local Compose부터 |
| 빠른 공개가 가장 중요한가? | 예 | 관리형 Cloud 우선 |
| 서버 장애를 직접 대응할 수 있는가? | 아니요 | 관리형 Cloud 우선 |
| 같은 환경을 여러 PC에서 재현해야 하는가? | 예 | Docker Compose |
| 이전 Supabase·Upstash 실습을 재사용하고 싶은가? | 예 | 관리형 Cloud 또는 혼합 |

## 배포 연결과 오류 확인

### 1. 배포 전에 알아야 할 것

로컬 실행과 배포 실행은 환경이 다릅니다.

| 구분 | 로컬 실행 | 배포 실행 |
| --- | --- | --- |
| 실행 위치 | 내 컴퓨터 | Render, Streamlit Cloud 같은 외부 서버 |
| 주소 | `http://127.0.0.1:8000` | `https://프로젝트명.onrender.com` |
| 환경 변수 | `.env` 파일 | 배포 서비스의 Environment Variables 또는 Secrets |
| 파일 저장 | 내 컴퓨터 폴더 | 서버 임시 저장소 또는 외부 DB |
| DB/Auth | Supabase Cloud | Supabase Cloud |

배포할 때 가장 많이 실수하는 부분은 `.env` 파일을 서버에 직접 올리려고 하는 것입니다. 배포 서비스에서는 `.env` 파일 대신 환경 변수 입력 화면에 값을 등록합니다.

### 6. 배포 순서 추천

처음에는 아래 순서를 추천합니다.

```text
1. Supabase schema.sql 실행
2. Upstash Redis 생성
3. backend_service 로컬 실행
4. backend_service Render 배포
5. Render /health 확인
6. Streamlit frontend 로컬 실행
7. Streamlit Cloud 배포
8. Streamlit secrets에 API_BASE_URL 등록
9. 최종 화면에서 API 호출 확인
```

### 7. 배포 전 체크리스트

```text
[ ] GitHub 저장소에 최신 코드가 push되어 있다.
[ ] backend_service에 requirements.txt가 있다.
[ ] Streamlit app.py 경로를 알고 있다.
[ ] .env 파일은 GitHub에 없다.
[ ] .env.example에는 예시 값만 있다.
[ ] Render Environment Variables에 backend secret을 등록했다.
[ ] Streamlit secrets에는 API_BASE_URL만 넣었다.
[ ] Supabase schema.sql을 실행했다.
[ ] Upstash Redis 연결 정보를 확인했다.
[ ] backend /health가 정상이다.
[ ] frontend가 backend 배포 주소를 호출한다.
```

### 8. 자주 나는 오류

| 오류 | 확인할 것 |
| --- | --- |
| Render 배포는 성공했지만 `/docs`가 안 열림 | Start Command의 `app.main:app`, `$PORT`, `0.0.0.0` 확인 |
| `ModuleNotFoundError` | `requirements.txt`에 패키지가 있는지 확인 |
| Supabase 연결 실패 | Render 환경 변수에 `SUPABASE_URL`, key가 들어갔는지 확인 |
| Gemini 호출 실패 | `GEMINI_API_KEY`, 모델명, 호출 제한 확인 |
| Streamlit에서 backend 연결 실패 | Streamlit secrets의 `API_BASE_URL`이 Render 주소인지 확인 |
| CORS 오류 | backend CORS 설정에 Streamlit 배포 URL을 허용했는지 확인 |

## 통합 서비스 배포 보안과 진단

### 배포 순서

처음 배포할 때는 아래 순서로 진행합니다.

```text
1. GitHub에 프로젝트 코드 업로드
2. Supabase Cloud에서 DB 프로젝트 생성
3. Supabase SQL Editor에서 schema.sql 실행
4. Upstash Redis database 생성
5. Render에 FastAPI backend 배포
6. Render backend의 /health 확인
7. Streamlit Community Cloud에 frontend 배포
8. Streamlit 화면에서 Render backend URL 연결 확인
```

Streamlit frontend는 Render backend URL을 알아야 합니다. 따라서 backend를 먼저 배포한 뒤 frontend를 배포하는 흐름이 가장 쉽습니다.

### 배포 전 체크

- [ ] `.env` 파일이 GitHub에 올라가지 않는가?
- [ ] `.gitignore`에 `.env`, `.venv`, `__pycache__`, `.pytest_cache`가 포함되어 있는가?
- [ ] Supabase SQL Editor에서 `schema.sql`을 실행했는가?
- [ ] backend 로컬 실행에서 `/health`, `/logs`, `/stream/logs`가 동작하는가?
- [ ] frontend 로컬 실행에서 backend API를 호출할 수 있는가?
- [ ] Supabase service role key 또는 secret key를 frontend에 넣지 않았는가?
- [ ] Streamlit에는 `API_BASE_URL`만 넣는가?

### 7. 보안 체크

배포 후 반드시 확인합니다.

- [ ] GitHub에 `.env`가 올라가지 않았는가?
- [ ] GitHub에 Supabase service role key 또는 secret key가 노출되지 않았는가?
- [ ] GitHub에 `REDIS_URL`이 노출되지 않았는가?
- [ ] Streamlit secrets에는 `API_BASE_URL`만 넣었는가?
- [ ] Render Environment Variables에만 backend 비밀값을 넣었는가?
- [ ] 발표 자료 캡처에 key 값이 보이지 않는가?

### 8. 초보자용 문제 해결 순서

문제가 생기면 아래 순서로 확인합니다.

```text
1. Render /health가 열리는가?
2. Render /docs가 열리는가?
3. Render /docs에서 POST /logs가 성공하는가?
4. Supabase Table Editor에 로그가 저장되는가?
5. Streamlit secrets의 API_BASE_URL이 Render URL과 같은가?
6. Render CORS_ALLOW_ORIGINS에 Streamlit URL이 들어 있는가?
7. Streamlit 화면에서 로그 생성과 조회가 되는가?
```

이 순서를 따르면 backend 문제인지, DB 문제인지, frontend 연결 문제인지 빠르게 구분할 수 있습니다.
