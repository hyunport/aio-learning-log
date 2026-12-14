"""호텔 정책 Tool을 제공하는 로컬 stdio MCP 서버."""

from mcp.server.fastmcp import FastMCP

from tools import policy_data

mcp = FastMCP("policy")


@mcp.tool()
def get_hotel_policy(topic: str) -> str:
    """checkin, checkout, cancel 중 하나의 호텔 정책을 조회합니다."""
    return policy_data(topic)


if __name__ == "__main__":
    mcp.run(transport="stdio")
