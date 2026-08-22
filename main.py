"""Met Éireann MCP Server entry point."""

import logging

from mcp.server.fastmcp import FastMCP

from src.tools.weather_tools import register_tools

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)

mcp = FastMCP("met-eireann")
register_tools(mcp)

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
