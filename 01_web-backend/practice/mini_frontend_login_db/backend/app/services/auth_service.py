# auth_service.py
from fastapi import HTTPException
from app.schemas.auth_scheme import(
    AuthCreate, AuthLogin, AuthPublic
)
from app.core.supabase_client import get_supabase

# 회원가입
def sign_up_process(auth: AuthCreate):
    supabase = get_supabase()

    existing = (
        supabase.table("customers")
        .select("id")
        .eq("id", auth.id)
        .execute()
    )

    if existing.data:
        raise HTTPException(
            status_code=409,
            detail="이미 사용 중인 아이디입니다.",
        )


    result = (
        supabase.table("customers")
        .insert({
            "id": auth.id,
            "pwd": auth.pwd,
            "name": auth.name,
        })
        .execute()
    )

    saved_customer = result.data[0]

    return AuthPublic(
        id=saved_customer["id"],
        name=saved_customer["name"],
    )


# 회원로그인
def sign_in_process(auth: AuthLogin):
    supabase = get_supabase()

    result = (
        supabase.table("customers")
        .select("id, name")
        .eq("id", auth.id)
        .eq("pwd", auth.pwd)
        .execute()
    )

    if not result.data:
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 올바르지 않습니다.",
        )

    customer = result.data[0]

    return AuthPublic(
        id=customer["id"],
        name=customer["name"],
    )

# 회원로그아웃
def sign_out_process(input_id:str):

    return AuthPublic(
        id = input_id,
    )