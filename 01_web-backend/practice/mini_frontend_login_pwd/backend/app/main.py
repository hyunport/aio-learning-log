from fastapi import FastAPI

import app.core.chat_config
from app.routers.auth_router import auth_router
from app.routers.chat_router import chat_router
from app.routers.product_router import product_router


tags_metadata = [
    {
        "name": "Auth",
        "description": "회원가입, 로그인, 로그아웃 및 비밀번호 변경 API입니다.",
    },
    {
        "name": "Chat",
        "description": "Gemini 모델에 사용자 메시지를 전달합니다.",
    },
    {
        "name": "Product",
        "description": "로컬 PostgreSQL의 상품을 생성·조회·수정·삭제합니다.",
    },
]

app = FastAPI(title="Main App", openapi_tags=tags_metadata)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(product_router)
