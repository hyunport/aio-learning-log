"""Tool을 호출하기 전에 필수 인자를 검사하고 부족한 정보를 질문한다."""

REQUIRED_ARGUMENTS = {
    "search_hotel": {"city", "checkin", "checkout"},
    "get_weather": {"city"},
}


def missing_arguments(tool_name: str, arguments: dict) -> list[str]:
    required = REQUIRED_ARGUMENTS.get(tool_name, set())
    return sorted(name for name in required if not arguments.get(name))


def clarification(tool_name: str, arguments: dict) -> str | None:
    missing = missing_arguments(tool_name, arguments)
    return f"다음 정보가 필요합니다: {', '.join(missing)}" if missing else None


print(clarification("search_hotel", {"city": "제주"}))

