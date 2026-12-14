"""명시적인 규칙으로 요청을 담당 역할에 연결한다."""


def route(message: str) -> list[str]:
    routes = []
    if "날씨" in message or "여행" in message:
        routes.append("weather")
    if "호텔" in message or "숙소" in message or "여행" in message:
        routes.append("hotel")
    return routes or ["general"]

