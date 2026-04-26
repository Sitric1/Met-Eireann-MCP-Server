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
| `get_weather(lat, lon)` | 24-hour forecast for any coordinate |
| `get_dublin_weather()` | Forecast for Dublin (53.3498, −6.2603) |
| `get_forecast_by_city(city)` | Forecast for a named Irish city or county |
| `get_weather_alerts()` | Guidance on where to find active warnings |
| `api_status()` | Check API connectivity |

### Supported locations for `get_forecast_by_city`

All 26 counties plus major towns: Dublin, Cork, Galway, Limerick, Waterford, Kilkenny, Sligo, Wexford, Drogheda, Dundalk, Tralee, Ennis, Athlone, Letterkenny, Mullingar, Belmullet, Malin Head, Shannon, Rosslare, Valentia, and all county names.

---

## Setup

### Requirements

- Python 3.11+
- pip

### Install

```bash
git clone https://github.com/Sitric1/Met-Eireann-MCP-Server.git
cd Met-Eireann-MCP-Server
pip install -e ".[dev]"
```

### Run

```bash
python main.py
```

### Claude Desktop config

Add to `claude_desktop_config.json`:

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

---

## Development

### Run tests

```bash
pytest
pytest --cov=src
```

### Project structure

```
Met-Eireann-MCP-Server/
├── main.py                          # MCP server entry point
├── pyproject.toml
├── src/
│   ├── clients/
│   │   └── met_eireann.py           # HTTP client (retries, rate limiting, XML fetch)
│   ├── services/
│   │   └── forecast_service.py      # XML parsing, caching, formatting
│   └── tools/
│       └── weather_tools.py         # MCP tool registrations
└── tests/
    ├── test_client.py
    ├── test_service.py
    └── test_tools.py
```

### Reliability features

- **Timeout:** 20s per request
- **Retries:** up to 3 attempts with exponential backoff (1s, 2s)
- **Rate limiting:** minimum 1s between outgoing requests
- **Caching:** 10-minute TTL per coordinate (up to 256 entries)
- **User-Agent:** identifies requests to Met Éireann
- **Graceful errors:** all tool failures return a readable string, never raise

---

## Limitations

- The point forecast API covers Ireland and nearby waters only.
- Weather alerts are not included in the point forecast API — see `get_weather_alerts()` for the official warnings page.
- Forecast resolution is hourly for the first 48 hours, then 6-hourly.

---

## Licence

MIT — see [LICENCE](LICENCE).
