# stdio is the default transport

`main.py` defaults to stdio transport so that `python main.py` works out of the
box with Claude Desktop and other local MCP clients. streamable-http is opt-in
via `--transport streamable-http` or the `MCP_TRANSPORT=streamable-http` env var,
intended for hosted deployments (e.g. Manufact Cloud, Docker).

Considered: defaulting to streamable-http on port 8000. Rejected because the
primary distribution channel is PyPI + Claude Desktop, which expects stdio.
Forcing users to pass `--transport stdio` would be friction for the common case.
