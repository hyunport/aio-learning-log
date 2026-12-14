"""모델과 도구의 왕복을 특정 SDK 없이 보여주는 완전한 Agent 반복 예제."""

import json
from dataclasses import dataclass
from typing import Protocol

from importlib import import_module

tool_module = import_module("01_tool_definition")
TOOLS = tool_module.TOOLS


@dataclass(frozen=True)
class ToolRequest:
    call_id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class ModelTurn:
    text: str = ""
    tool_requests: tuple[ToolRequest, ...] = ()


class ToolCallingModel(Protocol):
    def next_turn(self, events: list[dict]) -> ModelTurn: ...


def run_agent(model: ToolCallingModel, user_message: str, max_rounds: int = 5) -> str:
    events = [{"type": "user", "content": user_message}]
    for _ in range(max_rounds):
        turn = model.next_turn(events)
        if not turn.tool_requests:
            return turn.text
        for request in turn.tool_requests:
            tool = TOOLS.get(request.name)
            result = {"error": "unknown tool"} if tool is None else tool(**request.arguments)
            events.append({"type": "tool_result", "call_id": request.call_id, "output": result})
    raise RuntimeError("Agent가 최대 실행 횟수를 초과했습니다.")


class DemoModel:
    def next_turn(self, events: list[dict]) -> ModelTurn:
        result = next((event for event in events if event["type"] == "tool_result"), None)
        if result:
            return ModelTurn(text=f"조회 결과: {json.dumps(result['output'], ensure_ascii=False)}")
        return ModelTurn(tool_requests=(ToolRequest("call-1", "get_weather", {"city": "제주"}),))


if __name__ == "__main__":
    print(run_agent(DemoModel(), "제주 날씨 알려줘"))

