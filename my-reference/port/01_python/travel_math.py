"""다른 파일에서 가져다 쓰는 작은 업무 로직 모듈."""


def daily_budget(total_budget: int, days: int) -> int:
    if days < 1:
        raise ValueError("days는 1 이상이어야 합니다.")
    return total_budget // days

