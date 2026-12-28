"""Met Éireann MCP Server entry point."""

import argparse
import logging
import os

from mcp.server.fastmcp import FastMCP

from src.tools.weather_tools import register_tools

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)

mcp = FastMCP("met-eireann")
register_tools(mcp)


def resolve_transport(cli_arg: str | None = None, env_var: str | None = None) -> str:
    """Resolve the transport protocol.

    Priority: CLI argument > MCP_TRANSPORT env var > default (stdio).
    """
    if cli_arg:
        return cli_arg
    if env_var:
        return env_var
    return os.environ.get("MCP_TRANSPORT") or "stdio"


def main() -> None:
    parser = argparse.ArgumentParser(description="Met Éireann MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default=None,
        help="Transport protocol (default: stdio, or MCP_TRANSPORT env var)",
    )
    args = parser.parse_args()

    transport = resolve_transport(args.transport)
    if transport == "streamable-http":
        mcp.settings.host = "0.0.0.0"
        mcp.settings.port = int(os.environ.get("PORT", "8000"))
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
