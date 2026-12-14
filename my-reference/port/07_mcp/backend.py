"""HTTP·stdio MCP 연결을 유지하고 MCP Agent를 API로 제공한다."""

from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import find_dotenv, load_dotenv

from agent import run_openai_mcp_agent
from client import http_session, stdio_session

load_dotenv(find_dotenv(usecwd=True))


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        travel = await stack.enter_async_context(http_session())
        policy = await stack.enter_async_context(stdio_session())
        app.state.mcp_sessions = {"travel": travel, "policy": policy}
        yield


app = FastAPI(lifespan=lifespan)


class ToolRequest(BaseModel):
    city: str


class ChatRequest(BaseModel):
    message: str


@app.post("/weather")
async def weather(payload: ToolRequest) -> dict:
    result = await app.state.mcp_sessions["travel"].call_tool("get_weather", {"city": payload.city})
    return {"content": [item.model_dump() for item in result.content]}


@app.get("/resources/baggage")
async def baggage() -> dict:
    result = await app.state.mcp_sessions["travel"].read_resource("travel://policy/baggage")
    return {"content": [item.model_dump() for item in result.contents]}


@app.post("/chat")
async def chat(payload: ChatRequest) -> dict[str, str]:
    answer = await run_openai_mcp_agent(payload.message, app.state.mcp_sessions)
    return {"answer": answer}
