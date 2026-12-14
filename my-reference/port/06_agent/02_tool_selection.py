"""규칙 기반 선택으로 도구 선택 결과의 구조를 먼저 이해한다."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict


def select_tool(message: str) -> ToolCall | None:
    if "날씨" in message:
        city = message.replace("날씨", "").replace("알려줘", "").strip() or "서울"
        return ToolCall("get_weather", {"city": city})
    return None


print(select_tool("제주 날씨 알려줘"))

