"""WATCH 이후 값이 바뀌면 Transaction을 다시 시도해 갱신 손실을 막는다."""

from redis import Redis, WatchError


def increment_usage(client: Redis, user_id: str, amount: int, retries: int = 3) -> int:
    key = f"usage:{user_id}"
    for _ in range(retries):
        with client.pipeline() as pipe:
            try:
                pipe.watch(key)
                current = int(pipe.get(key) or 0)
                pipe.multi()
                pipe.set(key, current + amount)
                pipe.execute()
                return current + amount
            except WatchError:
                continue
    raise RuntimeError("동시 수정 충돌을 해결하지 못했습니다.")

