# Weather MCP: 독립 서비스 개발 환경

`mcp_server`(8010), `backend`(8000), `frontend`(8501)를 각자의 Python 환경과 Docker Compose 파일로 실행합니다. 날씨 데이터는 Open-Meteo, 답변은 선택한 OpenAI 또는 Gemini 모델을 사용합니다. Backend는 AWS Redis를 날씨 조회 캐시로 사용하고 AWS PostgreSQL 연결을 readiness 검사에서 확인합니다.

## 폴더와 환경 파일

각 서비스 폴더에는 `.venv/`, 로컬용 `.env`와 `.env.example`, Docker용 `.env.docker`와 `.env.docker.example`, `Dockerfile`, `compose.yml`, `.dockerignore`, `requirements.txt`가 있습니다. 실제 `.env` 파일과 `.venv/`는 Git 및 Docker 이미지에서 제외됩니다. 예시 파일만 공유합니다.

- `backend/.env`: `WEATHER_MCP_URL=http://127.0.0.1:8010/mcp`, LLM API 키, `REDIS_URL`, `DATABASE_URL`.
- `frontend/.env`: `BACKEND_URL=http://127.0.0.1:8000`.
- `mcp_server/.env`: `MCP_HOST=127.0.0.1`, `MCP_PORT=8010`, Open-Meteo URL.
- Docker용 URL은 공통 Docker 네트워크에서 `weather-mcp`, `backend` 서비스 이름을 사용합니다. 다른 호스트에 배치하면 각 서비스의 `.env.docker` URL을 실제 주소로 변경합니다.

`REDIS_URL`은 AWS Redis 연결 URL(예: `rediss://host:6379/0`), `DATABASE_URL`은 AWS PostgreSQL 연결 URL(예: `postgresql://user:password@host:5432/dbname?sslmode=require`)입니다. 실제 엔드포인트, 인증 정보, 네트워크 접근 권한은 사용자가 제공해야 합니다. AWS VPC 내부 전용 서비스는 로컬 PC에서 네트워크 경로가 없으면 연결되지 않습니다.

새 PC에서 시작할 때는 각 서비스 폴더에서 `python -m venv .venv`를 실행하고, 생성된 가상환경의 Python으로 `python -m pip install -r requirements.txt`를 실행합니다. 각 `.env.example`을 `.env`로, `.env.docker.example`을 `.env.docker`로 복사한 다음 실제 연결값을 입력합니다. 두 실제 환경 파일은 저장소에 올리지 않습니다.

## 로컬 실행

PowerShell 창 세 개에서 프로젝트 루트를 기준으로 순서대로 실행합니다.

```powershell
.\mcp_server\.venv\Scripts\python.exe .\mcp_server\server.py
.\backend\.venv\Scripts\python.exe -m uvicorn app:app --app-dir .\backend --host 127.0.0.1 --port 8000
.\frontend\.venv\Scripts\python.exe -m streamlit run .\frontend\app.py --server.address 127.0.0.1 --server.port 8501
```

브라우저에서 <http://127.0.0.1:8501>을 열고 Health Check 및 날씨 조회를 확인합니다. Backend의 `/health/ready`는 MCP, Redis, PostgreSQL이 모두 연결되어야 성공합니다. 날씨 응답은 Redis에 기본 600초 동안 캐시합니다.

## Docker 개별 실행

Docker Desktop 환경에서 세 Compose 프로젝트를 각각 실행합니다. 먼저 각 `.env.docker`에 필요한 실제 값을 입력합니다.

```powershell
docker network create weather-mcp-net
docker compose -f .\mcp_server\compose.yml up --build -d
docker compose -f .\backend\compose.yml up --build -d
docker compose -f .\frontend\compose.yml up --build -d
```

각 Compose 파일은 해당 서비스만 관리하고, 공통 외부 네트워크 `weather-mcp-net`을 사용합니다. 로컬 포트는 `127.0.0.1`에 바인딩합니다. 원격 서버에 각각 배포할 때는 서비스 URL과 공개 포트 정책을 그 환경에 맞게 조정해야 합니다. 이번 작업에는 원격 배포(CD)가 포함되지 않습니다.

## 테스트와 CI

```powershell
.\backend\.venv\Scripts\python.exe -m pytest .\backend -q
.\frontend\.venv\Scripts\python.exe -m pytest .\frontend -q
.\mcp_server\.venv\Scripts\python.exe -m pytest .\mcp_server -q
```

`.github/workflows/`의 세 워크플로는 해당 서비스 폴더가 변경됐을 때만 그 서비스의 테스트와 Docker 이미지 빌드를 실행합니다. GitHub Actions 규칙 때문에 워크플로 YAML은 저장소 루트의 지정된 경로에 위치하지만, 서비스 코드와 Docker 구성은 각 폴더에 독립적으로 있습니다. 현재 폴더는 Git 저장소가 아니므로 GitHub에 올리기 전에는 로컬 테스트로 검증합니다.
