"""실행 함수와 모델용 JSON Schema를 함께 정의한다."""


def get_weather(city: str) -> dict:
    return {"city": city, "condition": "맑음", "temperature": 23}


WEATHER_TOOL = {
    "type": "function",
    "name": "get_weather",
    "description": "도시의 현재 날씨를 조회합니다.",
    "parameters": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
        "additionalProperties": False,
    },
}


TOOLS = {"get_weather": get_weather}

