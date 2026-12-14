"""타입이 표시된 작은 함수로 계산 책임을 분리한다."""


def calculate_total(price_per_day: int, days: int, discount_rate: float = 0.0) -> int:
    if days < 1:
        raise ValueError("days는 1 이상이어야 합니다.")
    subtotal = price_per_day * days
    return round(subtotal * (1 - discount_rate))


if __name__ == "__main__":
    print(calculate_total(120_000, 3, 0.1))

