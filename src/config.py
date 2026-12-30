"""Resolve and validate server settings before allocating runtime resources."""

import os
from dataclasses import dataclass
from typing import Literal, cast

Transport = Literal["stdio", "streamable-http"]


def resolve_transport(cli_arg: str | None = None, env_var: str | None = None) -> Transport:
    """Use CLI selection, then MCP_TRANSPORT, then stdio."""
    value = cli_arg or (os.environ.get("MCP_TRANSPORT") if env_var is None else env_var)
    value = value or "stdio"
    if value not in ("stdio", "streamable-http"):
        raise ValueError("MCP_TRANSPORT must be 'stdio' or 'streamable-http'")
    return cast(Transport, value)


def _positive_integer(name: str, default: int, maximum: int | None = None) -> int:
    raw = os.environ.get(name, str(default))
    requirement = f"an integer between 1 and {maximum}" if maximum else "a positive integer"
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be {requirement}") from None
    if value <= 0 or (maximum is not None and value > maximum):
        raise ValueError(f"{name} must be {requirement}")
    return value


@dataclass(frozen=True)
class ServerConfig:
    """Validated configuration shared by the server and forecast service."""

    transport: Transport
    port: int
    cache_ttl: int
    cache_maxsize: int
    rate_limit: int
    rate_window: int

    @classmethod
    def from_environment(cls, cli_transport: str | None = None) -> "ServerConfig":
        transport = resolve_transport(cli_transport)
        return cls(
            transport=transport,
            port=_positive_integer("PORT", 8000, maximum=65535),
            cache_ttl=_positive_integer(
                "CACHE_TTL_SECONDS", 1800 if transport == "streamable-http" else 600
            ),
            cache_maxsize=_positive_integer("CACHE_MAX_ENTRIES", 256),
            rate_limit=_positive_integer("RATE_LIMIT_PER_CLIENT", 30),
            rate_window=_positive_integer("RATE_LIMIT_WINDOW_SECONDS", 60),
        )
