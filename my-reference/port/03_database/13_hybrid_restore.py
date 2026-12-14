"""Redis Session이 만료되면 PostgreSQL의 최근 대화로 복원한다."""

from collections.abc import Callable


def restore_session(
    user_id: str,
    read_redis: Callable[[str], list[dict]],
    read_postgres: Callable[[str], list[dict]],
    write_redis: Callable[[str, list[dict]], None],
) -> tuple[list[dict], str]:
    cached = read_redis(user_id)
    if cached:
        return cached, "redis"
    persistent = read_postgres(user_id)
    if persistent:
        write_redis(user_id, persistent)
    return persistent, "postgres"

