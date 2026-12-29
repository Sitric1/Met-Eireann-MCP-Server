"""Tests for main.py entry point and transport resolution."""

import asyncio
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from main import main
from src.config import ServerConfig


class TestResolveTransport:
    """Transport resolution priority: CLI arg > env var > default stdio."""

    def test_cli_arg_wins_over_everything(self):
        from main import resolve_transport

        with patch.dict(os.environ, {"MCP_TRANSPORT": "streamable-http"}):
            assert resolve_transport("stdio") == "stdio"

    def test_env_var_used_when_no_cli_arg(self):
        from main import resolve_transport

        with patch.dict(os.environ, {"MCP_TRANSPORT": "streamable-http"}):
            assert resolve_transport(None) == "streamable-http"

    def test_default_is_stdio(self):
        from main import resolve_transport

        with patch.dict(os.environ, {}, clear=True):
            assert resolve_transport(None) == "stdio"

    def test_empty_env_var_falls_through_to_stdio(self):
        from main import resolve_transport

        with patch.dict(os.environ, {"MCP_TRANSPORT": ""}):
            assert resolve_transport(None) == "stdio"

    def test_cli_arg_none_and_env_unset_returns_stdio(self):
        from main import resolve_transport

        with patch.dict(os.environ, {}, clear=True):
            assert resolve_transport(None, None) == "stdio"

    def test_explicit_env_var_parameter(self):
        from main import resolve_transport

        assert resolve_transport(None, "streamable-http") == "streamable-http"


@pytest.fixture(autouse=True)
def clean_settings(monkeypatch):
    for key in (
        "MCP_TRANSPORT",
        "PORT",
        "CACHE_TTL_SECONDS",
        "CACHE_MAX_ENTRIES",
        "RATE_LIMIT_PER_CLIENT",
        "RATE_LIMIT_WINDOW_SECONDS",
    ):
        monkeypatch.delenv(key, raising=False)


@pytest.mark.parametrize(
    "args,env,transport,ttl",
    [
        ([], {}, "stdio", 600),
        ([], {"MCP_TRANSPORT": "streamable-http"}, "streamable-http", 1800),
        (["--transport", "streamable-http"], {}, "streamable-http", 1800),
        (["--transport", "stdio"], {"MCP_TRANSPORT": "streamable-http"}, "stdio", 600),
        (["--transport", "streamable-http"], {"MCP_TRANSPORT": "stdio"}, "streamable-http", 1800),
        (["--transport", "stdio"], {"MCP_TRANSPORT": "invalid"}, "stdio", 600),
        (["--transport", "streamable-http"], {"CACHE_TTL_SECONDS": "120"}, "streamable-http", 120),
        ([], {"CACHE_TTL_SECONDS": "120"}, "stdio", 120),
    ],
)
def test_startup_uses_resolved_settings(args, env, transport, ttl):
    from src.services.forecast_service import ForecastService

    services = []

    def capture_service(**kwargs):
        service = ForecastService(**kwargs)
        services.append(service)
        return service

    def run(server, **kwargs):
        assert kwargs == {"transport": transport}
        assert services[0]._cache.ttl == ttl
        if transport == "streamable-http":
            assert server.settings.host == "0.0.0.0"
            assert server.settings.port == 9000
        tools = asyncio.run(server.list_tools())
        assert {tool.name for tool in tools} == {
            "get_weather",
            "get_dublin_weather",
            "get_forecast_by_city",
            "get_weather_alerts",
            "api_status",
        }
        # Invoke a registered MCP tool without contacting the upstream API.
        with patch.object(server, "get_context", return_value=SimpleNamespace(request_id="1")):
            result = asyncio.run(server.call_tool("get_forecast_by_city", {"city": "Atlantis"}))
        assert "Unknown location" in str(result)

    with (
        patch.dict(os.environ, {**env, "PORT": "9000"}),
        patch("sys.argv", ["main.py", *args]),
        patch("main.ForecastService", side_effect=capture_service),
        patch("main.FastMCP.run", autospec=True, side_effect=run),
    ):
        main()
    assert services[0]._client._http.is_closed


@pytest.mark.parametrize(
    "name",
    [
        "PORT",
        "CACHE_TTL_SECONDS",
        "CACHE_MAX_ENTRIES",
        "RATE_LIMIT_PER_CLIENT",
        "RATE_LIMIT_WINDOW_SECONDS",
    ],
)
@pytest.mark.parametrize("value", ["", "oops", "1.5", "0", "-1"])
def test_invalid_numbers_fail_before_allocating_client(name, value, monkeypatch, capsys):
    monkeypatch.setenv(name, value)
    monkeypatch.setattr("sys.argv", ["main.py"])
    with patch("main.MetEireannClient") as client, pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert name in capsys.readouterr().err
    client.assert_not_called()


@pytest.mark.parametrize(
    "args,env",
    [([], {"MCP_TRANSPORT": "sse"}), (["--transport", "sse"], {}), ([], {"PORT": "65536"})],
)
def test_invalid_transport_and_port(args, env, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["main.py", *args])
    with patch.dict(os.environ, env), patch("main.MetEireannClient") as client:
        with pytest.raises(SystemExit) as exc:
            main()
    assert exc.value.code == 2
    assert "error:" in capsys.readouterr().err
    client.assert_not_called()


def test_all_numeric_overrides(monkeypatch):
    for name, value in {
        "PORT": "65535",
        "CACHE_TTL_SECONDS": "1",
        "CACHE_MAX_ENTRIES": "2",
        "RATE_LIMIT_PER_CLIENT": "3",
        "RATE_LIMIT_WINDOW_SECONDS": "4",
    }.items():
        monkeypatch.setenv(name, value)
    assert ServerConfig.from_environment() == ServerConfig("stdio", 65535, 1, 2, 3, 4)


@pytest.mark.parametrize("error", [RuntimeError("server failed"), KeyboardInterrupt()])
def test_client_closed_on_server_error(error, monkeypatch):
    from src.clients.met_eireann import MetEireannClient

    client = MetEireannClient()
    monkeypatch.setattr("sys.argv", ["main.py"])
    with (
        patch("main.MetEireannClient", return_value=client),
        patch("main.FastMCP.run", side_effect=error),
    ):
        with pytest.raises(type(error)):
            main()
    assert client._http.is_closed


def test_import_does_not_create_client():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from unittest.mock import patch; "
            "guard = patch('httpx.Client', "
            "side_effect=AssertionError('client created on import')); "
            "guard.start(); import main; import src.tools.weather_tools",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
