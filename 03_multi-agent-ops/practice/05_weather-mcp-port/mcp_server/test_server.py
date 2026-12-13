import server


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


class FakeClient:
    def __init__(self, timeout):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def get(self, url, params):
        if "geocoding" in url:
            return FakeResponse({"results": [{"name": "서울", "latitude": 37.5, "longitude": 127.0}]})
        return FakeResponse({"daily": {"time": ["2026-10-02", "2026-10-03"], "temperature_2m_max": [22, 21], "temperature_2m_min": [13, 12], "precipitation_probability_max": [10, 20], "weather_code": [0, 1]}})


def test_weather_tool_returns_forecast(monkeypatch):
    monkeypatch.setattr(server.httpx, "Client", FakeClient)
    result = server.get_weather("서울", "tomorrow")
    assert result["success"] is True
    assert result["date"] == "2026-10-03"
    assert result["source"] == "Open-Meteo"
