"""Agent 역할별 Allowlist로 권한 범위를 제한한다."""

ALLOWED_TOOLS = {
    "weather": {"get_weather"},
    "hotel": {"search_hotel", "get_hotel_policy"},
    "supervisor": set(),
}


def assert_allowed(agent: str, tool: str) -> None:
    if tool not in ALLOWED_TOOLS.get(agent, set()):
        raise PermissionError(f"{agent}는 {tool}을 사용할 수 없습니다.")

