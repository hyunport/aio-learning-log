# Docker Image·Container·Volume·로컬 서비스

## Docker 기본 개념과 생애주기

이 문서는 Docker를 처음 사용하는 학생을 위한 준비 단계입니다. 목표는 Docker를
모두 배우는 것이 아니라, 이 과정의 Ollama·PostgreSQL·Redis를 안전하게
시작하고 상태를 확인할 수 있는 정도까지 익히는 것입니다.

### 1. 무엇을 설치하나요?

Windows에는 **Docker Desktop 하나만 설치**합니다. Ollama, PostgreSQL, Redis는
Windows 프로그램으로 각각 설치하지 않고 Linux Container로 실행합니다.

1. Docker Desktop Windows 설치 안내를 확인합니다.
2. PowerShell에서 `wsl --version`을 실행해 WSL 상태를 확인합니다.
3. WSL 업데이트가 필요하면 관리자 PowerShell에서 `wsl --update`를 실행합니다.
4. Docker Desktop을 설치하고 직접 실행합니다.
5. Docker Desktop이 Linux Container를 사용하고 있는지 확인합니다.

교육장 PC에서 가상화나 관리자 권한이 제한되어 설치할 수 없다면 Mock 예제를 먼저
진행합니다. Docker 설치 문제 때문에 `01`~`03`의 핵심 학습을 멈출 필요는 없습니다.

### 2. Image와 Container를 비유로 이해하기

```text
Image       실행 환경을 만드는 설계도
Container   설계도로 만든 실제 실행 공간
Port        Windows와 Container를 잇는 출입구
Volume      Container를 교체해도 남는 데이터 보관함
```

Image 하나로 여러 Container를 만들 수 있습니다. Container를 중지하는 것은
프로그램을 끄는 것과 비슷하며, Container나 Volume을 삭제하는 것과 다릅니다.

### 3. `docker run` 한 줄 읽기

이 과정에서 사용할 Redis 명령을 예로 봅니다.

```powershell
docker run -d `
  --name aidevs-redis `
  -p 6379:6379 `
  -v aidevs-redis-data:/data `
  redis:7 `
  redis-server --appendonly yes
```

| 부분 | 의미 |
| --- | --- |
| `docker run` | Image로 새 Container를 만들고 시작 |
| `-d` | 터미널 뒤에서 실행 |
| `--name aidevs-redis` | 사람이 읽기 쉬운 Container 이름 지정 |
| `-p 6379:6379` | `Windows Port:Container Port` 연결 |
| `-v aidevs-redis-data:/data` | Named Volume을 Container의 데이터 폴더에 연결 |
| `redis:7` | 사용할 Image와 Tag |
| 마지막 부분 | Container 안에서 실행할 명령 |

PowerShell의 줄 끝 `` ` ``은 다음 줄까지 하나의 명령이라는 뜻입니다. 뒤에 공백을
붙이면 줄 연결이 실패할 수 있으므로, 문제가 생기면 README의 명령을 다시 복사합니다.

### 4. Container의 생애주기

`docker run`은 **처음 한 번만** 사용합니다. 같은 이름의 Container가 이미 있으면
새로 만들지 말고 다시 시작합니다.

```powershell
docker ps
docker ps -a
docker stop aidevs-redis
docker start aidevs-redis
docker logs aidevs-redis
```

```text
docker run → 생성 + 시작
docker stop → 중지
docker start → 기존 Container 재시작
docker rm → Container 삭제
```

`docker ps`는 실행 중인 것만, `docker ps -a`는 중지된 Container까지 보여 줍니다.
명령이 실패하면 바로 삭제하지 말고 `docker ps -a`와 `docker logs`부터 확인합니다.

### 5. 무엇을 지워도 되나요?

| 명령 | 결과 | 이 과정의 기본 사용 |
| --- | --- | --- |
| `docker stop <이름>` | 실행만 중지, 데이터 유지 | 사용함 |
| `docker start <이름>` | 기존 Container 재시작 | 사용함 |
| `docker rm <이름>` | Container 삭제 | 원인을 확인한 뒤 사용 |
| `docker volume rm <이름>` | 저장 데이터 삭제 | 일반 실습에서는 사용하지 않음 |
| `docker system prune` | 여러 미사용 자원을 한꺼번에 정리 | 수업에서는 사용하지 않음 |

Container를 삭제해도 Named Volume이 남아 있으면 데이터를 다시 연결할 수 있습니다.
하지만 Volume을 삭제하면 PostgreSQL 데이터와 다운로드한 Ollama 모델 등이 사라질 수
있습니다. 삭제 명령은 이름과 보존할 데이터를 확인한 뒤 실행합니다.

### 6. 이번 과정과 다음 과정의 경계

```text
현재 05 과정
docker run → Container 하나씩 이해 → Python에서 연결

후속 운영 과정
Dockerfile → Docker Compose → 여러 서비스 연결 → AWS EC2 배포
```

이번 과정에서 Docker Compose를 먼저 외울 필요는 없습니다. Image, Container,
Port, Volume, 로그를 이해하면 나중에 Compose 파일이 여러 `docker run` 설정을
한곳에 기록한 것이라는 점을 자연스럽게 이해할 수 있습니다.

## 로컬 서비스의 역할

### Cloud 서비스와 비교

| Local Docker | 이전 과정의 Cloud 서비스 | 공통 역할 | 주요 차이 |
| --- | --- | --- | --- |
| PostgreSQL/pgvector | Supabase | 관계형 데이터와 Vector 저장 | 로컬에서는 시작·Schema·Volume을 직접 관리 |
| Redis | Upstash Redis | Cache, Session, TTL | 로컬에서는 프로세스·데이터 보존·장애를 직접 확인 |
| Ollama/Llama | OpenAI·Gemini | LLM 추론 | 로컬 자원을 사용하며 모델별 기능과 성능이 다름 |
| Container 실행 | Render 배포 | Backend 실행 환경 제공 | 로컬에서는 Port와 실행 상태를 직접 관리 |

Streamlit은 인프라 서비스가 아니라 Python Frontend Framework입니다. `05`에서도
그대로 사용하며, 로컬에서 실행한 Python Agent 또는 LangGraph Agent API를
선택해 호출합니다.

### 먼저 알아둘 네 가지

| 용어 | 이 과정에서의 의미 |
| --- | --- |
| Image | Container를 만들기 위한 실행 환경의 원본 |
| Container | Image로 만든 실행 중인 독립 프로세스 |
| Port | Windows에서 Container 서비스로 접근하는 연결 번호 |
| Volume | Container를 중지·교체해도 유지할 데이터 저장 공간 |

예를 들어 `-p 5433:5432`는 Windows의 `5433`번 Port를 PostgreSQL Container의
`5432`번 Port에 연결합니다. `-v aidevs-pgvector-data:...`는 DB 데이터를
Container 밖의 Docker Volume에 보존합니다.

### 서비스 역할

| 서비스 | 역할 | Host Port |
| --- | --- | ---: |
| Ollama | Llama 로컬 실행 | `11434` |
| PostgreSQL/pgvector | RAG, 장기 Memory, 실행 이력 | `5433` |
| Redis | 단기 상태, Cache, TTL | `6379` |

## Ollama 학습 포인트

### 학습 포인트

- GPT·Gemini는 Cloud API이고 Ollama/Llama는 Local 실행입니다.
- 모델 파일은 Docker Volume에 저장합니다.
- Structured Output과 Tool Calling 지원은 선택한 모델에 따라 확인해야 합니다.
- 로컬 실행이라고 해서 입력 검증과 권한 검사가 불필요한 것은 아닙니다.

## PostgreSQL과 pgvector 역할

### 역할

- `documents`: RAG Chunk와 Embedding
- `user_memories`: 사용자 장기 선호
- `conversation_messages`: 대화 이력
- `agent_runs`: Agent 실행 결과

서로 다른 Embedding 모델의 Vector는 같은 collection에서 비교하지 않습니다.

## Redis Key와 TTL

### TTL 실습

```powershell
docker exec -it aidevs-redis redis-cli SETEX agent:session:demo 60 active
docker exec -it aidevs-redis redis-cli TTL agent:session:demo
docker exec -it aidevs-redis redis-cli GET agent:session:demo
```

`SETEX`의 `60`은 60초 뒤 Key가 자동 삭제된다는 뜻입니다. `TTL`은 남은 시간을
초 단위로 보여 주며, `-2`는 Key가 없고 `-1`은 만료 시간이 없다는 뜻입니다.

### Key 규칙

```text
agent:session:{user_id}:{session_id}
agent:run:{run_id}
agent:cache:{provider}:{prompt_hash}
```

사용자별 Prefix와 TTL을 적용합니다. Redis를 장기 보존이 필요한 사용자 데이터의 유일한 저장소로 사용하지 않습니다.

이 설정에는 비밀번호가 없으므로 로컬 학습용으로만 사용하고 외부 네트워크에
공개하지 않습니다.
