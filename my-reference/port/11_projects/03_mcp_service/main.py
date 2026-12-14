"""HTTP·stdio MCP를 함께 연결하고 실제 Agent 질문을 실행한다."""

import asyncio
import sys
from contextlib import AsyncExitStack
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

mcp_dir = Path(__file__).resolve().parents[2] / "07_mcp"
sys.path.insert(0, str(mcp_dir))

from agent import run_openai_mcp_agent
from client import http_session, stdio_session

load_dotenv(find_dotenv(usecwd=True))


async def main(question: str) -> None:
    async with AsyncExitStack() as stack:
        travel = await stack.enter_async_context(http_session())
        policy = await stack.enter_async_context(stdio_session())
        answer = await run_openai_mcp_agent(question, {"travel": travel, "policy": policy})
        print(answer)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "제주 날씨와 호텔 체크인 정책을 알려줘"
    asyncio.run(main(question))

