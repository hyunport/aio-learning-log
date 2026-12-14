"""MCP 전송 계층과 분리된 Tool의 실제 업무 로직."""


def weather_data(city: str) -> dict:
    return {"city": city, "condition": "맑음", "temperature": 23}


def policy_data(topic: str) -> str:
    policies = {
        "checkin": "체크인은 오후 3시입니다.",
        "checkout": "체크아웃은 오전 11시입니다.",
        "cancel": "체크인 2일 전까지 무료 취소할 수 있습니다.",
    }
    return policies.get(topic, "정책을 찾지 못했습니다.")

