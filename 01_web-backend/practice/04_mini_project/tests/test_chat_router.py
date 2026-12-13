"""채팅 라우터가 올바른 HTTP 응답을 만드는지 확인하는 테스트입니다."""

from fastapi.testclient import TestClient

from app.main import app
from app.routers import chat_router
from app.schemas.chat_schema import ChatResponse


# TestClient를 사용하면 실제 서버를 실행하지 않고도 테스트용 요청을 보낼 수 있습니다.
client = TestClient(app)


def test_chat_gemini_returns_chat_response(monkeypatch):
    """정상 질문을 보내면 Gemini 답변이 성공 응답에 포함되는지 확인합니다."""

    # monkeypatch로 실제 Gemini 호출을 짧은 가짜 함수로 교체합니다.
    # 따라서 네트워크나 실제 API 키 없이 라우터 동작만 빠르게 검사할 수 있습니다.
    monkeypatch.setattr(
        chat_router,
        "call_gemini",
        lambda chat_request: ChatResponse(answer=f"응답: {chat_request.prompt}"),
    )

    # json 인자는 POST 요청의 JSON 본문(body)이 됩니다.
    response = client.post(
        "/chat/gemini",
        json={"user_id": "user-1", "prompt": "안녕"},
    )

    # assert는 조건이 참인지 검사하며, 거짓이면 테스트가 실패합니다.
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["data"]["answer"] == "응답: 안녕"


def test_chat_gemini_rejects_empty_prompt():
    """빈 질문이 Pydantic 검증에서 거부되는지 확인합니다."""

    response = client.post(
        "/chat/gemini",
        json={"user_id": "user-1", "prompt": ""},
    )

    # 스키마의 min_length=1 규칙을 위반하면 FastAPI가 자동으로 422를 반환합니다.
    assert response.status_code == 422
