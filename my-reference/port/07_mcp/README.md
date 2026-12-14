# MCP

| 파일 | 이 파일에서 배우는 내용 |
|---|---|
| `http_server.py` | 네트워크로 공유하는 Streamable HTTP MCP 서버 |
| `stdio_server.py` | 자식 프로세스로 실행하는 stdio MCP 서버 |
| `tools.py` | MCP 전송 방식과 무관한 실제 업무 로직 |
| `memory_store.py` | 사용자별 장기 기억의 동의·조회·삭제 정책 |
| `memory_server.py` | 기억 기능을 MCP Tool로 제공하는 방법 |
| `client.py` | 두 전송 방식의 연결·도구 조회·도구 호출 차이 |
| `agent.py` | MCP Tool 발견, 이름 충돌 방지, 실제 OpenAI 연속 호출 |
| `backend.py` | HTTP·stdio Session 수명 관리, Resource와 Agent API |
| `frontend.py` | Backend를 호출하는 Streamlit 대화 화면 |
| `tests/test_mcp.py` | 도구 자체의 입력·출력 계약 테스트 |

HTTP 서버는 여러 클라이언트가 접속하는 독립 서비스에 적합하고, stdio 서버는 Agent가 로컬 프로세스의 생명주기를 관리할 때 적합합니다.

실행 순서:

```powershell
cd port/07_mcp
python http_server.py
# 다른 터미널
uvicorn backend:app --reload
```

`backend.py`가 stdio 서버는 직접 시작하지만 HTTP 서버는 독립 실행되어 있어야 합니다.
