"""Tests for main.py entry point and transport resolution."""

import os
from unittest.mock import patch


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


class TestMainFunction:
    """The main() function should call mcp.run with the resolved transport."""

    def test_main_stdio_default(self):
        with patch("main.mcp") as mock_mcp, patch.dict(os.environ, {}, clear=True):
            from main import main

            with patch("sys.argv", ["main.py"]):
                main()
            mock_mcp.run.assert_called_once_with(transport="stdio")

    def test_main_streamable_http_via_env(self):
        with (
            patch("main.mcp") as mock_mcp,
            patch.dict(os.environ, {"MCP_TRANSPORT": "streamable-http", "PORT": "9000"}),
        ):
            from main import main

            with patch("sys.argv", ["main.py"]):
                main()
            mock_mcp.run.assert_called_once_with(transport="streamable-http")
            assert mock_mcp.settings.host == "0.0.0.0"
            assert mock_mcp.settings.port == 9000

    def test_main_streamable_http_via_cli(self):
        with patch("main.mcp") as mock_mcp, patch.dict(os.environ, {}, clear=True):
            from main import main

            with patch("sys.argv", ["main.py", "--transport", "streamable-http"]):
                main()
            mock_mcp.run.assert_called_once_with(transport="streamable-http")
            assert mock_mcp.settings.host == "0.0.0.0"
            assert mock_mcp.settings.port == 8000
