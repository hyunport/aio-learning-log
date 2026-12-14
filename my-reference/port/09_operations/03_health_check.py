"""Liveness와 Readiness가 답하는 질문을 분리한다."""

from fastapi import FastAPI, Response, status

app = FastAPI()


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
def ready(response: Response) -> dict:
    dependencies = {"database": True, "redis": True, "mcp": True}
    if not all(dependencies.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"ready": all(dependencies.values()), "dependencies": dependencies}

