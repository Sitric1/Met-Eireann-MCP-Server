# Met Éireann MCP Server — CLAUDE.md

## Project Overview

A Model Context Protocol (MCP) server exposing Irish weather data from Met Éireann
to AI assistants. Zero auth required — all data is from the official Met Éireann
Open Access Forecast API.

Users can ask their AI things like:
- "What's the weather forecast for Dublin this weekend?"
- "What's the forecast for Cork tomorrow?"
- "What's the weather like in Galway right now?"

## Data Source

All data flows through the official Met Éireann Open Access Forecast API:

```
http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast
```

No API key required. No user signup needed. Returns XML (locationforecast schema).

Original Met Éireann open data: https://www.met.ie/climate/available-data/historical-data

**Licence note:** Met Éireann open data licence requires that weather warnings are
displayed alongside any forecast data. Handle this in tool descriptions.

## Tech Stack

- **Runtime:** Python 3.11+
- **MCP SDK:** `mcp[cli]`
- **HTTP client:** `httpx`
- **XML parsing:** `xml.etree.ElementTree` (stdlib)
- **Caching:** `cachetools` (TTLCache, 10-minute TTL)
- **Package manager:** `pip` / `pyproject.toml`

## Project Structure

```
Met-Eireann-MCP-Server/
├── src/
│   ├── __init__.py
│   ├── clients/
│   │   └── met_eireann.py        # HTTP client: fetches & parses XML
│   ├── services/
│   │   └── forecast_service.py   # XML parsing, caching, LLM-friendly formatting
│   └── tools/
│       └── weather_tools.py      # MCP tool definitions
├── tests/
│   ├── test_client.py
│   ├── test_service.py
│   └── test_tools.py
├── main.py                       # MCP server entry point
├── pyproject.toml
├── CLAUDE.md
└── README.md
```

## Architecture

```
main.py
  └── weather_tools.py       # registers MCP tools
        └── forecast_service.py   # business logic, caching, text formatting
              └── met_eireann.py  # HTTP + XML → ET.Element
```

### HTTP Client (`src/clients/met_eireann.py`)

`MetEireannClient.get_point_forecast(lat, lon)` — fetches XML, returns `ET.Element`.
Handles retries (×3, exponential backoff), rate limiting (≥1s between requests),
and raises `ValueError` / `ConnectionError` on failure.

### Forecast Service (`src/services/forecast_service.py`)

`ForecastService` wraps the client with:
- `_parse_xml(root)` — parses `<product class="pointData">` into flat dicts
- `_format_forecasts(forecasts)` — merges instant + period entries into readable text
- TTLCache keyed on `(round(lat,4), round(lon,4))`
- `IRISH_LOCATIONS` dict mapping city/county names → `(lat, lon)`

### MCP Tools (`src/tools/weather_tools.py`)

| Tool | Description |
|------|-------------|
| `get_weather` | 24-hour forecast for any lat/lon |
| `get_dublin_weather` | Shortcut for Dublin (53.3498, -6.2603) |
| `get_forecast_by_city` | Forecast for a named Irish city or county |
| `get_weather_alerts` | Placeholder — active weather warnings |
| `api_status` | Health check against the upstream API |

## Available Cities / Counties

All 26 counties plus major cities are in `IRISH_LOCATIONS`:

```
dublin, cork, galway, limerick, waterford, kilkenny, sligo, wexford,
drogheda, dundalk, tralee, ennis, athlone, letterkenny, mullingar,
belmullet, malin head, shannon, rosslare, valentia,
carlow, cavan, donegal, kildare, laois, leitrim, longford,
louth, mayo, meath, monaghan, offaly, roscommon, tipperary,
westmeath, wicklow, clare, kerry
```

## Error Handling Rules

- Never crash the MCP server on a bad API response
- Return a human-readable error string as the tool result
- Wrap all client calls in try/catch inside `ForecastService`
- If data fields are null/undefined, return graceful "data unavailable" messages

## Code Style

- Python 3.11+, type annotations throughout
- Each layer in its own module: `clients/`, `services/`, `tools/`
- No inline HTTP calls outside `src/clients/met_eireann.py`
- Tool input validation before service calls (e.g. valid city name check)
- Return plain readable text from tools, not raw dicts or XML

## MCP Server Config (claude_desktop_config.json)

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

## Development Commands

```bash
pip install -e ".[dev]"   # Install with dev extras
pytest                    # Run tests (42 tests)
python main.py            # Run MCP server directly
```

## Definition of Done (MVP)

- [x] `get_weather` returns wind/rain/temp for a lat/lon
- [x] `get_forecast_by_city` works for all 26 counties + major cities
- [x] `get_dublin_weather` shortcut works
- [x] `api_status` reports upstream health
- [x] All tools tested (42/42 passing)
- [ ] `get_weather_alerts` returns active Met Éireann warnings
- [ ] README with install instructions and example prompts
- [ ] Repo public on GitHub with MIT licence

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues for `Sitric1/Met-Eireann-MCP-Server`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
