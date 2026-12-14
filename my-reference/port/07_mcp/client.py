"""Streamable HTTP와 stdio MCP 연결에서 공통으로 ClientSession을 사용한다."""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


@asynccontextmanager
async def http_session(url: str = "http://localhost:8001/mcp"):
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


@asynccontextmanager
async def stdio_session():
    server = Path(__file__).with_name("stdio_server.py")
    params = StdioServerParameters(command=sys.executable, args=[str(server)])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def list_tool_names(session: ClientSession) -> list[str]:
    response = await session.list_tools()
    return [tool.name for tool in response.tools]

