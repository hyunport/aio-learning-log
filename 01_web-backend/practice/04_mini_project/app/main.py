"""FastAPI 애플리케이션을 생성하고 각 기능의 라우터를 연결합니다."""

from fastapi import FastAPI

# chat_config를 가져오는 순간 프로젝트 루트의 .env 파일이 로드됩니다.
import app.core.chat_config
from app.routers.chat_router import chat_router
from app.routers.product_router import product_router

# Swagger 문서(/docs)에서 API 그룹별로 보여 줄 설명입니다.
tags_metadata = [
    {
        "name": "Chat",
        "description": "Gemini 모델을 사용해 사용자 메시지에 답변합니다.",
    },
    {
        "name": "Product",
        "description": "Supabase에 저장된 상품을 생성·조회·수정·삭제합니다.",
    },
]


# FastAPI 객체가 웹 애플리케이션의 시작점입니다.
app = FastAPI(title="Main App", openapi_tags=tags_metadata)


# 각 라우터에 등록된 URL을 하나의 FastAPI 애플리케이션에 합칩니다.
app.include_router(chat_router)
app.include_router(product_router)
