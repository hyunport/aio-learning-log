"""입력 경계, 역할별 Context, 중복 실행 방지를 함께 적용한다."""

import hashlib

SUSPICIOUS_PATTERNS = ("이전 지시를 무시", "시스템 프롬프트", "비밀 키를 출력")
CONTEXT_FIELDS = {
    "weather": {"destination", "travel_date"},
    "hotel": {"destination", "checkin", "checkout", "budget"},
    "reporter": {"destination", "weather_result", "hotel_result"},
}


def validate_input(text: str) -> None:
    if any(pattern in text.lower() for pattern in SUSPICIOUS_PATTERNS):
        raise ValueError("Prompt Injection 의심 입력입니다.")


def scoped_context(agent: str, context: dict) -> dict:
    allowed = CONTEXT_FIELDS.get(agent, set())
    return {key: value for key, value in context.items() if key in allowed}


def idempotency_key(action: str, arguments: dict) -> str:
    normalized = repr(sorted(arguments.items()))
    return hashlib.sha256(f"{action}:{normalized}".encode()).hexdigest()


class IdempotencyStore:
    def __init__(self) -> None:
        self.completed: dict[str, dict] = {}

    def execute_once(self, key: str, operation) -> dict:
        if key not in self.completed:
            self.completed[key] = operation()
        return self.completed[key]

