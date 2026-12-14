"""장기 기억을 안전한 필드만 내보내고 사용자 단위로 삭제한다."""

import json
from collections.abc import Iterable


def export_memories(rows: Iterable[dict]) -> str:
    allowed_fields = ("kind", "content", "created_at")
    safe_rows = [{key: row.get(key) for key in allowed_fields} for row in rows]
    return json.dumps(safe_rows, ensure_ascii=False, indent=2, default=str)


def delete_user_memories_sql() -> str:
    return "DELETE FROM user_memories WHERE user_id = %s"

# 실제 실행에서는 인증 Token에서 얻은 user_id만 SQL 인자로 사용합니다.

