"""검색 가능한 공통 필드를 가진 서비스 로그를 Supabase에 저장한다."""

from datetime import datetime, timezone
from supabase import Client


def record_service_log(client: Client, *, trace_id: str, service: str, level: str, event: str, details: dict) -> dict:
    row = {
        "trace_id": trace_id,
        "service": service,
        "level": level,
        "event": event,
        "details": details,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return client.table("service_logs").insert(row).execute().data[0]

