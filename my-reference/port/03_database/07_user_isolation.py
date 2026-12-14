"""모든 저장·조회 키에 인증된 사용자 범위를 포함한다."""

import hashlib


def safe_cache_key(user_id: str, session_id: str) -> str:
    if not user_id or not session_id:
        raise ValueError("사용자와 세션 ID가 필요합니다.")
    digest = hashlib.sha256(f"{user_id}:{session_id}".encode()).hexdigest()
    return f"user-session:{digest}"


def conversation_query(user_id: str) -> tuple[str, tuple[str]]:
    sql = "SELECT id, title FROM conversations WHERE user_id = %s ORDER BY created_at DESC"
    return sql, (user_id,)

