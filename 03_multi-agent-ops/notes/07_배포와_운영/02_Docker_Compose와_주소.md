# Docker Compose·서비스 주소·환경변수·Volume

## Compose 설정 해설

### 기본 `compose.yml`

현재 수업 PC에 이미 실행 중인 PostgreSQL·Redis·Ollama를 재사용합니다.

```text
frontend Container → backend Container
                         ├─ host.docker.internal:6379 Redis
                         ├─ host.docker.internal:5433 PostgreSQL
                         ├─ host.docker.internal:11434 Ollama
                         ├─ OpenAI HTTPS API
                         └─ Gemini HTTPS API
```

`host.docker.internal`은 Container에서 Windows Host 방향으로 접근하는 이름입니다.
Backend Container에서 `127.0.0.1`은 Backend Container 자기 자신을 뜻합니다.

Frontend가 Backend에 접근할 때 사용하는 환경 변수 이름은 `BACKEND_URL`입니다.

```text
Host에서 Frontend 직접 실행 → 기본값 http://127.0.0.1:8000
Docker Compose 실행        → http://backend:8000
```

이 프로젝트는 `API_BASE_URL`을 사용하지 않습니다.

### 선택 `compose.full-stack.yml`

공용 Container가 없는 PC에서 전체 환경을 별도로 만듭니다.

```text
frontend → backend → redis
                   → database
                   → 선택 ollama
```

같은 Compose Network에서는 `redis`, `database`, `ollama`, `backend` 같은 Service 이름을
DNS 주소로 사용합니다.

### 설정 주소 비교

| 호출 위치 | PostgreSQL | Redis | Ollama |
| --- | --- | --- | --- |
| Host Python | `127.0.0.1:5433` | `127.0.0.1:6379` | `127.0.0.1:11434` |
| 기본 Backend Container | `host.docker.internal:5433` | `host.docker.internal:6379` | `host.docker.internal:11434` |
| Full Stack Backend | `database:5432` | `redis:6379` | `ollama:11434` |

### 환경 변수 역할

```text
POSTGRES_USER·POSTGRES_PASSWORD·POSTGRES_DB
└─ Full Stack PostgreSQL Container 초기 생성

DATABASE_URL
└─ 기본 Backend가 기존 공용 PostgreSQL에 접속

REDIS_URL
└─ 기본 Backend가 기존 공용 Redis에 접속
```

Full Stack Compose는 Backend 주소를 내부 Service 이름으로 명시적으로 바꾸므로 같은
`.env`를 사용해도 Host 주소와 혼동하지 않습니다.

### init.sql 실행 시점

```text
기본 compose.yml
└─ 기존 PostgreSQL 재사용 → init_database.py를 최초 한 번 실행

compose.full-stack.yml
└─ 새 PostgreSQL Volume 생성 → docker-entrypoint-initdb.d가 init.sql 자동 실행
```

`docker-entrypoint-initdb.d`의 SQL은 PostgreSQL 데이터 디렉터리가 비어 있을 때만 자동
실행됩니다. 이미 만들어진 공용 Database에 Application Container만 연결하면 자동으로
실행되지 않습니다.

### Volume

기본 Compose는 Application Container만 만들기 때문에 공용 저장소의 기존 Volume을
변경하지 않습니다. Full Stack Compose는 다음 전용 Volume을 만듭니다.

```text
redis_data    → Redis AOF 데이터
postgres_data → Chat과 여행 메모
ollama_data   → 내려받은 Model
```

일반 `down`은 Volume을 유지하고 `down -v`는 삭제합니다.

## 저장소 역할

### 5. 저장소 역할

| 서비스 | 저장 내용 | 기본 실행에서 관리 위치 |
| --- | --- | --- |
| Redis | 최근 대화·Session·요청 횟수 | 기존 공용 Redis Container |
| PostgreSQL | 전체 Chat 이력·여행 메모 | 기존 공용 PostgreSQL Container |
| Ollama | Llama·Gemma Model | 기존 공용 Ollama Container |

Full Stack 방식에서는 이 폴더의 `redis_data`, `postgres_data`, `ollama_data` Volume을
사용합니다.

## Container 연결 문제

### Docker 서비스가 연결되지 않을 때

다음 순서로 한 단계씩 확인합니다.

```text
Docker Desktop 실행 여부
→ Linux Container 모드
→ docker info
→ docker ps -a
→ Container 상태
→ docker logs <container-name>
→ Host Port 충돌
→ Docker Volume
→ .env 연결 주소
```

```powershell
docker ps -a
docker logs aidevs-redis
docker logs aidevs-pgvector
docker logs aidevs-ollama
```

`docker ps`에는 실행 중인 Container만 표시됩니다. 중지된 Container까지 보려면
`docker ps -a`를 사용합니다. Container를 삭제하기 전에는 Volume에 보존해야 할
실습 데이터가 있는지 먼저 확인합니다.

### Docker 오류 메시지별 첫 확인

| 오류·증상 | 뜻 | 먼저 할 일 |
| --- | --- | --- |
| Docker daemon에 연결할 수 없음 | CLI는 있지만 Engine이 준비되지 않음 | Docker Desktop 실행 후 `docker info` |
| Container name이 이미 사용 중 | 같은 이름의 중지된 Container가 있음 | `docker ps -a`, 필요하면 `docker start <이름>` |
| Port가 이미 할당됨 | Host Port를 다른 프로세스가 사용 중 | 아래 Port 확인 명령 실행 |
| Container가 바로 종료됨 | 내부 서비스 시작 실패 | `docker logs <이름>` |
| Image를 가져오지 못함 | 네트워크·프록시·Registry 문제 가능 | 오류 원문과 네트워크 확인 |
| WSL 관련 오류 | WSL 또는 가상화 준비 문제 | `wsl --version`, 필요하면 `wsl --update` |

이름 충돌을 해결하려고 기존 Container부터 삭제하지 않습니다. 과정에서 만든
`aidevs-*` Container라면 대부분 `docker start <이름>`으로 다시 사용할 수 있습니다.

### `localhost`로 연결되지 않을 때

실행 위치에 따라 주소가 달라집니다.

| 호출 위치 | 연결 주소 예 |
| --- | --- |
| Windows에서 실행한 Python | `127.0.0.1:5433`, `127.0.0.1:6379` |
| 같은 Docker Compose 안의 Container | `postgres:5432`, `redis:6379` |

Container 안의 `localhost`는 Windows Host나 다른 Container가 아니라 그
Container 자신을 의미합니다. `05`의 `docker run` 실습에서는 Host Port로
연결하고, 후속 멀티 에이전트 운영 과정의 Docker Compose에서는 서비스 이름과
내부 Port로 연결합니다.

### 포트 충돌이 발생할 때

```powershell
Get-NetTCPConnection -State Listen |
    Where-Object LocalPort -In 11434,5433,6379,8000,8001,8501
```

이미 사용 중인 Port의 프로세스나 Container를 먼저 확인합니다. 원인을 모른 채
프로세스를 강제 종료하지 않습니다.

### 삭제 명령 주의

```text
docker stop             실행만 중지
docker rm               Container 삭제
docker volume rm        저장 데이터 삭제
docker system prune     여러 미사용 자원을 일괄 정리
```

수업의 정상 종료는 `docker stop`입니다. `docker volume rm`과
`docker system prune`은 데이터 범위를 설명할 수 있을 때만 사용합니다.
