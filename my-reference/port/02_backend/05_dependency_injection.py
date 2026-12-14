"""인증처럼 반복되는 준비 작업을 Depends로 주입한다."""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()


def authenticated_user(authorization: str | None = Header(default=None)) -> str:
    if authorization != "Bearer learning-token":
        raise HTTPException(status_code=401, detail="invalid token")
    return "user-1"


CurrentUser = Annotated[str, Depends(authenticated_user)]


@app.get("/me")
def me(user_id: CurrentUser) -> dict[str, str]:
    return {"user_id": user_id}

