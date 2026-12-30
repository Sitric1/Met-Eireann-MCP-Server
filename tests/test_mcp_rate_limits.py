"""Rate-limit contracts through real stdio and streamable-http MCP clients."""

import os
import socket
import subprocess
import sys
import time
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import timedelta
from pathlib import Path
from typing import cast

import anyio
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult, TextContent

Server = tuple[Callable[[], AbstractAsyncContextManager[ClientSession]], Path, Path]


@pytest.fixture(params=["stdio", "streamable-http"])
def server(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Server]:
    clock = tmp_path / "clock"
    clock.write_text("100")
    upstream = tmp_path / "requests"
    upstream.touch()
    root = Path(__file__).resolve().parents[1]
    env = {
        **os.environ,
        "PYTHONPATH": str(root),
        "MCP_TRANSPORT": "stdio",
        "RATE_LIMIT_PER_CLIENT": "1",
        "RATE_LIMIT_WINDOW_SECONDS": "60",
        "TEST_CLOCK": str(clock),
        "TEST_REQUESTS": str(upstream),
    }
    command = [sys.executable, "-m", "tests.rate_limit_server"]
    process = None
    if request.param == "streamable-http":
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env["PORT"] = str(port)
        process = subprocess.Popen(
            [*command, "--transport", "streamable-http"],
            env=env,
            cwd=root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 10
        while True:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                    break
            except OSError:
                if process.poll() is not None or time.monotonic() >= deadline:
                    process.terminate()
                    process.wait(timeout=10)
                    pytest.fail("MCP HTTP test server failed to start")
                time.sleep(0.02)

    @asynccontextmanager
    async def connect() -> AsyncIterator[ClientSession]:
        if request.param == "stdio":
            transport = stdio_client(
                StdioServerParameters(
                    command=sys.executable,
                    args=command[1:],
                    env=env,
                    cwd=str(root),
                )
            )
        else:
            transport = streamable_http_client(f"http://127.0.0.1:{port}/mcp")
        async with transport as streams:
            async with ClientSession(
                streams[0],
                streams[1],
                read_timeout_seconds=timedelta(seconds=10),
            ) as session:
                await session.initialize()
                yield session

    try:
        yield connect, clock, upstream
    finally:
        if process:
            process.terminate()
            process.wait(timeout=10)


def text(result: CallToolResult) -> str:
    assert not result.isError
    return "\n".join(block.text for block in result.content if block.type == "text")


def test_successive_request_ids_share_session_quota(server: Server) -> None:
    connect, _, _ = server

    async def scenario() -> None:
        async with connect() as client:
            first = await client.call_tool("get_forecast_by_city", {"city": "Atlantis"})
            second = await client.call_tool("get_forecast_by_city", {"city": "Atlantis"})
            assert "Unknown" in text(first)
            # ClientSession assigns a new JSON-RPC request ID to each call.
            assert "Rate limit exceeded" in text(second)

    anyio.run(scenario)


TOOLS: list[tuple[str, dict[str, str | float]]] = [
    ("get_weather", {"lat": 53.35, "lon": -6.26}),
    ("get_dublin_weather", {}),
    ("get_forecast_by_city", {"city": "Cork"}),
    ("get_weather_alerts", {}),
    ("api_status", {}),
]


@pytest.mark.parametrize("first_tool,arguments", TOOLS)
def test_every_tool_consumes_shared_quota_before_upstream(
    server: Server, first_tool: str, arguments: dict[str, str | float]
) -> None:
    connect, _, upstream = server

    async def scenario() -> None:
        async with connect() as client:
            first = text(await client.call_tool(first_tool, arguments))
            assert "Rate limit" not in first
            assert upstream.read_text(), "Allowed calls must exercise the real HTTP client"
            before = upstream.read_text()
            for name, args in TOOLS:
                assert "Rate limit exceeded" in text(await client.call_tool(name, args))
            assert upstream.read_text() == before

    anyio.run(scenario)


def test_quota_recovers_at_window_boundary(server: Server) -> None:
    connect, clock, _ = server

    async def scenario() -> None:
        async with connect() as client:
            assert "Unknown" in text(
                await client.call_tool(
                    "get_forecast_by_city",
                    {"city": "Atlantis"},
                )
            )
            clock.write_text("159.99")
            assert "Rate limit exceeded" in text(await client.call_tool("api_status"))
            clock.write_text("160")
            assert "online" in text(await client.call_tool("api_status"))

    anyio.run(scenario)


def test_independent_clients_have_independent_allowances(server: Server) -> None:
    connect, _, _ = server

    async def scenario() -> None:
        async with connect() as first, connect() as second:
            args = {"city": "Atlantis"}
            assert "Unknown" in text(await first.call_tool("get_forecast_by_city", args))
            assert "Rate limit exceeded" in text(await first.call_tool("api_status"))
            assert "Unknown" in text(await second.call_tool("get_forecast_by_city", args))
            assert "Rate limit exceeded" in text(await second.call_tool("api_status"))

    anyio.run(scenario)


def test_calls_without_session_share_anonymous_quota(monkeypatch: pytest.MonkeyPatch) -> None:
    from mcp.server.fastmcp import FastMCP

    from src.services.forecast_service import ForecastService
    from src.tools import weather_tools

    monkeypatch.setenv("RATE_LIMIT_PER_CLIENT", "1")
    monkeypatch.setattr(weather_tools, "_service", ForecastService())
    mcp = FastMCP("anonymous-test")
    weather_tools.register_tools(mcp)

    async def scenario() -> None:
        # FastMCP's public call interface has no transport session in this context.
        first, _ = await mcp.call_tool("get_forecast_by_city", {"city": "Atlantis"})
        second, _ = await mcp.call_tool("api_status", {})
        assert "Unknown" in cast(list[TextContent], first)[0].text
        assert "Rate limit exceeded" in cast(list[TextContent], second)[0].text

    anyio.run(scenario)


def test_expired_client_records_are_reclaimed_on_later_mcp_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    from mcp.server.fastmcp import FastMCP
    from mcp.shared.memory import create_connected_server_and_client_session

    from src.services import forecast_service
    from src.tools import weather_tools

    now = [100.0]
    monkeypatch.setenv("RATE_LIMIT_PER_CLIENT", "1")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setattr(forecast_service, "time", SimpleNamespace(monotonic=lambda: now[0]))
    service = forecast_service.ForecastService()
    monkeypatch.setattr(weather_tools, "_service", service)
    mcp = FastMCP("cleanup-test")
    weather_tools.register_tools(mcp)

    async def scenario() -> None:
        for _ in range(10):
            async with create_connected_server_and_client_session(mcp) as client:
                assert "Unknown" in text(
                    await client.call_tool(
                        "get_forecast_by_city",
                        {"city": "Atlantis"},
                    )
                )
        now[0] = 160.0
        async with create_connected_server_and_client_session(mcp) as client:
            assert "Unknown" in text(
                await client.call_tool(
                    "get_forecast_by_city",
                    {"city": "Atlantis"},
                )
            )
            # Storage reclamation has no protocol output: this is the only
            # internal assertion; all activity above enters through MCP.
            assert len(service._rate_limiter._calls) == 1

    anyio.run(scenario)
