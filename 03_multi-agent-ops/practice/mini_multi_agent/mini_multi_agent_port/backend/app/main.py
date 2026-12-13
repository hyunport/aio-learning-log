from fastapi import FastAPI

from app.routers.contracts import router
from app.routers.workflow import router as workflow_router


app = FastAPI(
    title="Mini Multi-Agent Port · Codex Project Prompt",
    description="강사 자료 두 개를 분석해 로컬 Codex용 개발 프롬프트를 만듭니다.",
    version="1.0.0",
)
# 기존 contracts.py의 동적 async-runs 경로보다 구체적인 Supervisor URL을 먼저 등록한다.
app.include_router(workflow_router)
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Mini Multi-Agent Port Practice Guide API", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "project": "mini_multi_agent_port"}
