"""예상 가능한 도메인 오류를 HTTP 응답으로 변환한다."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI()


@app.get("/items/{item_id}")
def read_item(item_id: int) -> dict:
    if item_id != 1:
        raise HTTPException(status_code=404, detail="item not found")
    return {"id": 1, "name": "example"}


@app.exception_handler(RuntimeError)
async def runtime_error_handler(_, error: RuntimeError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})

