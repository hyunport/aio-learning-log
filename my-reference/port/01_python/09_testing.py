"""정상값·경계값·오류값을 pytest로 검증한다."""

import pytest

from travel_math import daily_budget


def test_daily_budget() -> None:
    assert daily_budget(300_000, 3) == 100_000


def test_daily_budget_boundary() -> None:
    assert daily_budget(1, 1) == 1


def test_daily_budget_rejects_zero_days() -> None:
    with pytest.raises(ValueError):
        daily_budget(100_000, 0)

