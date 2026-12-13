"""간단한 설정으로 서버를 실행할 때 사용하는 별도의 진입점입니다."""

from fastapi import FastAPI

# 이 모듈을 불러오면 .env 환경 변수가 먼저 로드됩니다.
import app.core.chat_config
from app.routers.chat_router import chat_router
from app.routers.product_router import product_router

# uvicorn은 아래의 app 객체를 찾아 FastAPI 서버를 실행합니다.
app = FastAPI(title="Main App")

# 채팅 API와 상품 API의 URL을 현재 애플리케이션에 등록합니다.
app.include_router(chat_router)
app.include_router(product_router)


# 프로젝트 루트 폴더에서 아래 명령으로 개발 서버를 실행할 수 있습니다.
# uvicorn app.port:app --reload
