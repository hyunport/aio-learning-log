# chat_service.py
import os

from fastapi import HTTPException
from google import genai

from app.core.supabase_config import get_supabase
from app.schemas.chat_schema import ChatRequest, ChatResponse


def call_gemini(chat_request:ChatRequest)->ChatResponse:
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    client = genai.Client(api_key=api_key)

     # Gemini에 사용자 질문 전달
    response = client.models.generate_content(
        model = model,
        contents = chat_request.prompt,
    )    
    
    answer = response.text

    # Supabase 연결
    supabase = get_supabase()

    # 2. Supabase에 로그인 사용자 ID, 질문, 답변 저장
    result = (
        supabase.table("chats")
        .insert(
            {
                "user_id": chat_request.user_id,
                "question": chat_request.prompt,
                "answer": answer,
            }
        )
        .execute()
    )

    if not result.data:
        raise HTTPException(
            status_code=500,
            detail="대화 내용 저장에 실패했습니다.",
    )

    return ChatResponse(answer=answer)