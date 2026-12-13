"""Google Gemini SDK를 사용해 실제 답변을 생성하는 서비스입니다."""

import os

from google import genai

from app.schemas.chat_schema import ChatRequest, ChatResponse


def call_gemini(chat_request: ChatRequest) -> ChatResponse:
    """채팅 요청을 Gemini에 보내고 답변을 ChatResponse로 변환합니다."""

    # 비밀값은 코드에 직접 쓰지 않고 .env에서 환경 변수로 읽습니다.
    api_key = os.getenv("GEMINI_API_KEY")

    # GEMINI_MODEL이 없으면 두 번째 인자인 기본 모델명을 사용합니다.
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    # API 키를 이용해 Google GenAI 클라이언트를 생성합니다.
    client = genai.Client(api_key=api_key)

    # 사용자의 prompt를 지정한 Gemini 모델에 보내 답변 생성을 요청합니다.
    response = client.models.generate_content(
        model=model,
        contents=chat_request.prompt,
    )

    # 외부 SDK의 응답을 프로젝트 내부의 일정한 응답 모델로 변환합니다.
    return ChatResponse(answer=response.text)
