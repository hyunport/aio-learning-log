"""채팅 관련 HTTP 요청을 받아 서비스 계층으로 전달합니다."""

from fastapi import APIRouter

from app.core.api_response import ApiResponse
from app.schemas.chat_schema import ChatRequest
from app.services.chat_service import call_gemini

# tags 값은 Swagger 문서에서 이 API를 Chat 그룹으로 묶어 줍니다.
chat_router = APIRouter(tags=["Chat"])


# POST /chat/gemini 요청이 들어오면 FastAPI가 JSON 본문을 ChatRequest로 검증합니다.
@chat_router.post("/chat/gemini")
def chat_gemini(chat_request: ChatRequest) -> ApiResponse:
    """사용자의 질문을 Gemini에 전달하고 공통 응답 형식으로 반환합니다."""

    # 실제 Gemini 호출은 서비스 계층에 맡기고, 라우터는 HTTP 응답을 조립합니다.
    response = ApiResponse(
        success=True,
        message="정상 !",
        data=call_gemini(chat_request),
    )
    return response
