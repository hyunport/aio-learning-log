"""Supabase 클라이언트를 한 번 생성해 재사용합니다."""

from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_supabase_key, get_supabase_url


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    return create_client(
        get_supabase_url(),
        get_supabase_key(),
    )
