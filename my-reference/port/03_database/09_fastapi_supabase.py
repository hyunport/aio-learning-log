"""인증된 사용자 ID를 모든 Supabase Query 조건에 포함한다."""

import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from supabase import Client, create_client

app = FastAPI()


def supabase_client() -> Client:
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


def current_user(authorization: str | None = Header(default=None), client: Client = Depends(supabase_client)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    response = client.auth.get_user(authorization.removeprefix("Bearer "))
    if response.user is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return response.user.id


UserId = Annotated[str, Depends(current_user)]
Supabase = Annotated[Client, Depends(supabase_client)]


@app.get("/notes")
def list_notes(user_id: UserId, client: Supabase) -> list[dict]:
    return client.table("notes").select("id,title").eq("user_id", user_id).execute().data

