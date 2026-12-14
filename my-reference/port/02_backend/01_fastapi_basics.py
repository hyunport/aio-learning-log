"""경로·쿼리·본문을 한 파일에서 확인하는 최소 FastAPI 예제."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class MemoCreate(BaseModel):
    title: str
    content: str = ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/memos/{memo_id}")
def read_memo(memo_id: int, detail: bool = False) -> dict:
    return {"id": memo_id, "title": "예시", "detail": detail}


@app.post("/memos", status_code=201)
def create_memo(payload: MemoCreate) -> dict:
    return {"id": 1, **payload.model_dump()}

