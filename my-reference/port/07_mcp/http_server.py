"""날씨 Tool과 수하물 Resource를 제공하는 HTTP MCP 서버."""

from mcp.server.fastmcp import FastMCP

from tools import weather_data

mcp = FastMCP("travel", host="0.0.0.0", port=8001)


@mcp.tool()
def get_weather(city: str) -> dict:
    """도시의 현재 날씨를 조회합니다."""
    return weather_data(city)


@mcp.resource("travel://policy/baggage")
def baggage_policy() -> str:
    return "기내 수하물은 10kg 이하 1개까지 허용됩니다."


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
