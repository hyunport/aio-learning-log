from tools import policy_data, weather_data
from memory_store import MemoryStore


def test_weather_contract() -> None:
    result = weather_data("서울")
    assert result["city"] == "서울"
    assert isinstance(result["temperature"], int)


def test_policy_contract() -> None:
    assert "오후 3시" in policy_data("checkin")


def test_memory_isolated_and_deletable(tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory.db")
    store.save("user-1", "room", "금연", consented=True)
    assert store.list("user-1") == [{"key": "room", "value": "금연"}]
    assert store.list("user-2") == []
    assert store.delete("user-1", "room") is True
