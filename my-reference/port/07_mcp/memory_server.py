"""동의와 사용자 격리를 적용한 장기 기억 MCP 서버."""

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from memory_store import MemoryStore

mcp = FastMCP("memory")
store = MemoryStore(Path(os.getenv("MEMORY_DB_PATH", "memory.db")))


@mcp.tool()
def save_memory(user_id: str, key: str, value: str, consented: bool) -> dict:
    """동의한 비민감 사용자 정보를 저장합니다."""
    store.save(user_id, key, value, consented)
    return {"saved": True, "key": key}


@mcp.tool()
def list_memories(user_id: str) -> list[dict]:
    """해당 사용자의 기억만 조회합니다."""
    return store.list(user_id)


@mcp.tool()
def delete_memory(user_id: str, key: str) -> dict:
    """사용자가 지정한 기억을 삭제합니다."""
    return {"deleted": store.delete(user_id, key)}


if __name__ == "__main__":
    mcp.run(transport="stdio")

