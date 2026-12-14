"""Authorization 헤더의 토큰을 Supabase Auth로 검증한다."""

from fastapi import Header, HTTPException
from supabase import Client


def current_user(client: Client, authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    token = authorization.removeprefix("Bearer ")
    response = client.auth.get_user(token)
    if response.user is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return response.user.id

