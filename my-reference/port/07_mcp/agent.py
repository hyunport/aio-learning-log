"""OpenAI가 여러 MCP 서버의 Tool을 반복 호출하고 최종 답을 만드는 Agent."""

import json
import os
from dataclasses import dataclass

from mcp import ClientSession
from openai import AsyncOpenAI


@dataclass(frozen=True)
class RegisteredTool:
    public_name: str
    server_name: str
    original_name: str
    description: str
    input_schema: dict


async def discover(server_name: str, session: ClientSession) -> list[RegisteredTool]:
    response = await session.list_tools()
    return [
        RegisteredTool(
            public_name=f"{server_name}__{tool.name}",
            server_name=server_name,
            original_name=tool.name,
            description=tool.description or "",
            input_schema=tool.inputSchema,
        )
        for tool in response.tools
    ]


async def call_registered(tool: RegisteredTool, sessions: dict[str, ClientSession], arguments: dict) -> str:
    result = await sessions[tool.server_name].call_tool(tool.original_name, arguments)
    return json.dumps([item.model_dump() for item in result.content], ensure_ascii=False)


def openai_schema(tool: RegisteredTool) -> dict:
    return {
        "type": "function",
        "name": tool.public_name,
        "description": tool.description,
        "parameters": tool.input_schema,
    }


async def run_openai_mcp_agent(message: str, sessions: dict[str, ClientSession], max_rounds: int = 8) -> str:
    tools = []
    for server_name, session in sessions.items():
        tools.extend(await discover(server_name, session))
    registry = {tool.public_name: tool for tool in tools}
    schemas = [openai_schema(tool) for tool in tools]

    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    events: list = [{"role": "user", "content": message}]

    for _ in range(max_rounds):
        response = await client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=events,
            tools=schemas,
        )
        events.extend(item.model_dump(exclude_none=True) for item in response.output)
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text

        for call in calls:
            tool = registry.get(call.name)
            if tool is None:
                output = json.dumps({"error": "unknown_tool"})
            else:
                try:
                    output = await call_registered(tool, sessions, json.loads(call.arguments))
                except Exception as error:
                    output = json.dumps({"error": type(error).__name__, "message": str(error)})
            events.append({"type": "function_call_output", "call_id": call.call_id, "output": output})

    raise RuntimeError("MCP Agent가 최대 Tool 호출 횟수를 초과했습니다.")
