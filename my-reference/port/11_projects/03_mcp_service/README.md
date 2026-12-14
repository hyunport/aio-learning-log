# MCP Service

## 이 프로젝트에서 배우는 내용

독립 HTTP MCP와 로컬 stdio MCP를 하나의 Agent가 발견하고 호출하는 구조를 설계합니다.

## 조합할 코드

- MCP 서버: `07_mcp/http_server.py`, `07_mcp/stdio_server.py`
- 연결 관리: `07_mcp/client.py`
- 이름 충돌과 호출: `07_mcp/agent.py`
- API와 화면: `07_mcp/backend.py`, `07_mcp/frontend.py`

`main.py`는 두 MCP Session을 실제로 열고 Agent에 질문하는 프로젝트 실행 진입점입니다.

```powershell
cd port/07_mcp
python http_server.py
# 다른 터미널
cd port/11_projects/03_mcp_service
python main.py "제주 날씨와 호텔 체크인 정책을 알려줘"
```

MCP 서버 오류는 Agent 오류와 구분하고, 서버별 Timeout과 재연결 정책을 둡니다.

