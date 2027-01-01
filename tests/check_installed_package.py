"""Check an installed copy of the server through a real MCP stdio client.

Not collected by pytest, because it must run in an environment where the built
wheel is installed, not the checkout. CI runs it in the `package` job. README.md
has the commands for running it locally.
"""

import sys
import sysconfig
import tempfile
from datetime import timedelta
from importlib.metadata import version
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult

EXPECTED_TOOLS = {
    "get_weather",
    "get_dublin_weather",
    "get_forecast_by_city",
    "get_weather_alerts",
    "api_status",
}


async def exercise(command: Path, cwd: str) -> tuple[set[str], CallToolResult]:
    """Start the server, then return its MCP Tool names and the result of one call."""
    server = StdioServerParameters(command=str(command), cwd=cwd)
    async with stdio_client(server) as (read, write):
        timeout = timedelta(seconds=30)
        async with ClientSession(read, write, read_timeout_seconds=timeout) as session:
            await session.initialize()
            tools = {tool.name for tool in (await session.list_tools()).tools}
            # An unknown Location is answered without calling Met Éireann.
            result = await session.call_tool("get_forecast_by_city", {"city": "Atlantis"})
            return tools, result


def main() -> None:
    # Look beside this interpreter, so another install on PATH can't be checked by mistake.
    scripts = Path(sysconfig.get_path("scripts"))
    command = scripts / ("met-eireann-mcp.exe" if sys.platform == "win32" else "met-eireann-mcp")
    if not command.exists():
        sys.exit(f"{command} not found. Install the built wheel in this environment first.")

    checkout = Path(__file__).resolve().parents[1]
    if Path(sys.prefix).resolve().is_relative_to(checkout):
        sys.exit(f"{sys.prefix} is inside the checkout. Use an environment outside it.")

    with tempfile.TemporaryDirectory() as cwd:
        tools, result = anyio.run(exercise, command, cwd)

    if tools != EXPECTED_TOOLS:
        sys.exit(f"Expected MCP Tools {sorted(EXPECTED_TOOLS)}, found {sorted(tools)}")
    text = "\n".join(block.text for block in result.content if block.type == "text")
    if result.isError or not text.startswith("Unknown location 'Atlantis'"):
        sys.exit(f"Unexpected get_forecast_by_city result: {text}")

    installed = version("met-eireann-mcp-server")
    print(f"OK: met-eireann-mcp {installed} listed {len(EXPECTED_TOOLS)} MCP Tools and ran one")


if __name__ == "__main__":
    main()
