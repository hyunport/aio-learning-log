"""애플리케이션 생성과 Router 연결만 담당한다."""

from fastapi import FastAPI

from .routers.memos import router as memo_router


def create_app() -> FastAPI:
    app = FastAPI(title="Port Memo API")
    app.include_router(memo_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()

