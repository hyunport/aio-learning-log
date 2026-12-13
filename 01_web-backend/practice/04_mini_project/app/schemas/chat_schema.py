"""채팅 API가 주고받는 데이터의 구조와 검증 규칙을 정의합니다."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """사용자가 채팅 API에 보내야 하는 요청 본문입니다."""

    # min_length=1은 빈 문자열을 허용하지 않는다는 뜻입니다.
    # examples 값은 Swagger 문서에서 입력 예시로 표시됩니다.
    user_id: str = Field(min_length=1, examples=["id01"])
    prompt: str = Field(min_length=1, examples=["안녕!"])


class ChatResponse(BaseModel):
    """Gemini의 답변을 클라이언트에 전달할 때 사용하는 모델입니다."""

    # 답변 역시 한 글자 이상이어야 Pydantic 검증을 통과합니다.
    answer: str = Field(min_length=1, examples=["안녕하세요!"])
