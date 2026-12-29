"""Met Éireann MCP Server entry point."""

import argparse
import logging

from mcp.server.fastmcp import FastMCP

from src.clients.met_eireann import MetEireannClient
from src.config import ServerConfig
from src.config import resolve_transport as resolve_transport
from src.services.forecast_service import ForecastService
from src.tools.weather_tools import register_tools


def main() -> None:
    parser = argparse.ArgumentParser(description="Met Éireann MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default=None,
        help="Transport protocol (default: stdio, or MCP_TRANSPORT env var)",
    )
    args = parser.parse_args()
    try:
        config = ServerConfig.from_environment(args.transport)
    except ValueError as exc:
        parser.error(str(exc))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )
    with MetEireannClient() as client:
        service = ForecastService(
            client=client,
            cache_ttl=config.cache_ttl,
            cache_maxsize=config.cache_maxsize,
            rate_limit=config.rate_limit,
            rate_window=config.rate_window,
        )
        mcp = FastMCP("met-eireann")
        register_tools(mcp, service)
        if config.transport == "streamable-http":
            mcp.settings.host = "0.0.0.0"
            mcp.settings.port = config.port
        mcp.run(transport=config.transport)


if __name__ == "__main__":
    main()
