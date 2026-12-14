# Port 학습 레퍼런스

기존 `aidevs` 실습에서 중복을 줄이고, 개발할 때 다시 참고하기 쉬운 형태로 정리한 예제 모음입니다.

## 학습 순서

| 폴더 | 내용 |
|---|---|
| `00_start` | 실행 환경과 문제 해결 기준 |
| `01_python` | Python 핵심 문법과 비동기 처리 |
| `02_backend` | FastAPI 계층 구조와 API 테스트 |
| `03_database` | Supabase·PostgreSQL·Redis 사용 구분 |
| `04_frontend` | Streamlit 화면과 Backend 연동 |
| `05_llm` | OpenAI·Gemini·Ollama 공통 호출 구조와 RAG |
| `06_agent` | 도구 호출, Agent 반복, 기억, 승인, 평가 |
| `07_mcp` | HTTP·stdio MCP 서버와 Agent 연결 |
| `08_multi_agent` | 역할 계약, 라우팅, 오케스트레이션 |
| `09_operations` | 재시도, 대체 처리, 상태 점검, 장애 복구 |
| `10_deployment` | Docker·GitHub Actions·AWS 명령 |
| `11_projects` | 앞의 내용을 조합하는 통합 프로젝트 기준 |

각 폴더의 `README.md`에는 **각 파일에서 배우는 내용**, 실행 순서, 관련 기존 자료가 적혀 있습니다.

기존 과정의 학습 항목이 새 파일 어디에 반영됐는지는 [`COVERAGE.md`](./COVERAGE.md)에서 확인합니다. 내용을 통합하거나 제외할 때는 이 대응표에 근거와 상태를 남깁니다.

## 사용 방법

```powershell
cd port
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

외부 서비스가 필요한 예제는 `.env` 값을 설정한 뒤 실행합니다. Python 기본 문법과 순수 로직 예제는 API 키 없이 실행할 수 있습니다.

## 기존 자료와의 관계

- 기존 폴더는 변경하거나 삭제하지 않습니다.
- 반복된 단계별 코드는 최종 흐름이 보이는 예제로 통합했습니다.
- Docker와 AWS에서는 애플리케이션 복사본 대신 `11_projects`의 서비스를 사용합니다.
- PostgreSQL과 Redis는 실제 사용 목적이 드러나는 예제만 유지했습니다.
