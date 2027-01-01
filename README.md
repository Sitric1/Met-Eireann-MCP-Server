# Met Éireann MCP Server

An MCP (Model Context Protocol) server that exposes Irish weather forecasts to AI assistants via the **official Met Éireann Open Access Forecast API**.

```
http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast
```

No API key required. All data is public open data from Met Éireann.

---

## Data Source

**Official API:** `http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast`

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| `lat` | float | Latitude (−90 to 90) |
| `long` | float | Longitude (−180 to 180) |

Example:

```
http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast?lat=53.3498&long=-6.2603
```

The API returns XML in the [Met.no locationforecast 1.9](https://api.met.no/weatherapi/locationforecast/1.9/documentation) format. This server parses the XML and converts it to LLM-friendly plain text.

**Licence:** Met Éireann open data is published under the [Met Éireann Open Data Licence](https://www.met.ie/climate/available-data/historical-data).

---

## MCP Tools

| Tool | Description |
|------|-------------|
| `get_weather(lat, lon)` | Forecast for any coordinate in Ireland (bounding-box validated) |
| `get_dublin_weather()` | Forecast for Dublin (53.3498, −6.2603) |
| `get_forecast_by_city(city)` | Forecast for a named Irish city or county |
| `get_weather_alerts()` | Active Met Éireann weather warnings from the official RSS feed |
| `api_status()` | Check API connectivity |

Every forecast response includes a licence-mandated warnings line pointing to
https://www.met.ie/warnings.

`get_weather_alerts` shows each Weather Warning in plain text with its detail link
when supplied. It reports no active warnings only when the RSS channel has
a recognised Met Éireann warnings title, known metadata and no items.
If the feed cannot be read, check
[Met Éireann](https://www.met.ie/warnings) for current warnings.

Temperature and wind are readings at a single time. Each **Forecast Period**
has its own line showing the UTC start and end, precipitation and any weather
symbol, even without a reading at the start. `Precip: n/a` means the amount
was not supplied. Periods are ordered by start, then end, then displayed text;
identical rows appear once. Overlapping totals (such as one hour and six hours
starting at noon) are alternatives, not amounts to add together.

### Supported locations for `get_forecast_by_city`

All 26 counties plus major towns: Dublin, Cork, Galway, Limerick, Waterford, Kilkenny, Sligo, Wexford, Drogheda, Dundalk, Tralee, Ennis, Athlone, Letterkenny, Mullingar, Belmullet, Malin Head, Shannon, Rosslare, Valentia, and all county names.

---

## Setup

### Requirements

- Python 3.11+
- pip and git

### Install

```bash
pip install git+https://github.com/Sitric1/Met-Eireann-MCP-Server.git
```

The package isn't on PyPI yet. To work on the code, follow
[CONTRIBUTING.md](CONTRIBUTING.md) instead.

### Run

```bash
# stdio (default, for Claude Desktop and local MCP clients)
met-eireann-mcp

# streamable-http (for hosted/remote deployments)
met-eireann-mcp --transport streamable-http
# or: MCP_TRANSPORT=streamable-http met-eireann-mcp
```

### Claude Desktop config

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "met-eireann": {
      "command": "met-eireann-mcp",
      "args": []
    }
  }
}
```

Or with a local clone:

```json
{
  "mcpServers": {
    "met-eireann": {
      "command": "python",
      "args": ["/absolute/path/to/Met-Eireann-MCP-Server/main.py"]
    }
  }
}
```

### Docker

```bash
docker build -t met-eireann-mcp .
docker run -p 8000:8000 met-eireann-mcp
```

Hosted mode currently accepts requests addressed to `localhost` only. Public
domains and IP addresses are rejected until
[#12](https://github.com/Sitric1/Met-Eireann-MCP-Server/issues/12) is fixed.

---

## Configuration

| Env var | Default | Description |
|---------|---------|-------------|
| `MCP_TRANSPORT` | `stdio` | Transport: `stdio` or `streamable-http` |
| `PORT` | `8000` | Port for streamable-http |
| `CACHE_TTL_SECONDS` | `600` (stdio) / `1800` (http) | Forecast cache TTL |
| `CACHE_MAX_ENTRIES` | `256` | Max cached locations |
| `RATE_LIMIT_PER_CLIENT` | `30` | Max tool calls per client per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window in seconds |

CLI `--transport` takes precedence over `MCP_TRANSPORT`. The default cache TTL
is selected from the resolved transport; `CACHE_TTL_SECONDS` overrides it.
All numeric settings must be positive integers, and `PORT` must be between 1
and 65535. Invalid settings stop startup with an error naming the setting.
The upstream HTTP client is created after validation and closed on server exit.

Every MCP Tool, including `api_status`, consumes the same sliding-window allowance
before any upstream request (cached results and invalid locations also count).
When exhausted, tools return a readable “Rate limit exceeded” message; calls become
available again as earlier calls leave the configured window. Rejected calls do
not extend that window.

Client identity is the SDK's server session: one stdio connection, or one
server-issued streamable-http session shared across its HTTP requests. JSON-RPC
request IDs and client-supplied metadata are not identities. Separate sessions
have separate allowances; reconnecting with a new session starts a new allowance.
If no session is available (for example, a direct FastMCP call outside a transport),
all such calls share one anonymous quota in the server process. Limits are local
to each server process, not a distributed or authenticated user quota.

Inactive client records are removed on the next tool call after their last
accepted call leaves the window, including clients that never reconnect.

---

## Contributing

Contributions are welcome, including your first one. [CONTRIBUTING.md](CONTRIBUTING.md)
covers setup, checks and opening a pull request.

Please report security problems privately. See [SECURITY.md](SECURITY.md).

---

## Development

### Run tests

```bash
pytest                          # offline tests only
pytest -m integration           # live API smoke tests
pytest --cov=src                # with coverage
```

### Run every check

```bash
pre-commit run --all-files      # ruff, mypy and the offline tests
```

### Check the built package

CI builds the wheel, installs it in a clean environment and uses it through an
MCP client. To do the same on Linux or macOS:

```bash
pip install build
python -m build
env_dir="$(mktemp -d)"
python -m venv "$env_dir"
"$env_dir/bin/pip" install dist/*.whl
"$env_dir/bin/python" -I tests/check_installed_package.py
```

If `dist/` holds wheels from earlier versions, delete it before building.

### Project structure

```
Met-Eireann-MCP-Server/
├── main.py                          # MCP server entry point
├── pyproject.toml
├── AGENTS.md                        # rules for AI coding tools
├── CONTRIBUTING.md
├── GLOSSARY.md                      # domain language
├── Dockerfile
├── src/
│   ├── config.py                    # startup settings
│   ├── clients/
│   │   └── met_eireann.py           # HTTP client (forecast + warnings RSS)
│   ├── services/
│   │   └── forecast_service.py      # XML parsing, caching, rate limiting, formatting
│   └── tools/
│       └── weather_tools.py         # MCP tool registrations
├── tests/
│   ├── test_client.py
│   ├── test_service.py
│   ├── test_tools.py
│   ├── test_main.py
│   ├── test_mcp_rate_limits.py
│   ├── test_integration.py
│   └── check_installed_package.py   # run by CI against the built wheel
└── docs/
    └── adr/                         # architecture decision records
```

### Reliability features

- **Timeout:** 20s per request
- **Retries:** up to 3 attempts with exponential backoff (1s, 2s)
- **Rate limiting:** minimum 1s between outgoing requests; per-client tool-call limit
- **Caching:** TTL cache per coordinate (up to 256 entries, configurable TTL)
- **Bounding box:** coordinates restricted to Ireland and nearby waters
- **User-Agent:** identifies requests to Met Éireann
- **Graceful errors:** all tool failures return a readable string, never raise

---

## Limitations

- The point forecast API covers Ireland and nearby waters only (lat 51.4–55.5, lon −10.6–−5.9).
- Weather alerts come from the Met Éireann RSS feed, which links to CAP files for full details.
- Forecast resolution is hourly for the first 48 hours, then 6-hourly.

---

## Licence

MIT — see [LICENCE](LICENCE).
