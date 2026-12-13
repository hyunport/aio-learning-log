"""환경변수에서 Supabase 연결 정보를 읽습니다."""

import os

from dotenv import load_dotenv


load_dotenv()


def get_supabase_url() -> str:
    url = os.getenv("SUPABASE_URL", "").strip()
    if not url:
        raise RuntimeError("SUPABASE_URL 환경변수가 설정되지 않았습니다.")
    return url


def get_supabase_key() -> str:
    # 신규 Secret Key를 우선 사용하고, 기존 환경변수 이름도 호환합니다.
    key = (
        os.getenv("SUPABASE_SECRET_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )
    if not key:
        raise RuntimeError("SUPABASE_SECRET_KEY 환경변수가 설정되지 않았습니다.")
    return key
