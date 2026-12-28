# MCP-only, not a general-purpose library

This project is an MCP server and nothing else. The client and service layers
(`src/clients/`, `src/services/`) are internal implementation details, not a
public Python API. If someone wants Irish weather data in Python, they should use
the Met Éireann API directly or a dedicated library — not import from this repo.

Considered: exposing `ForecastService` as an importable library alongside the MCP
server. Rejected because maintaining a public Python API surface (versioning,
docs, backwards compatibility) is a separate project with separate costs.
