# 🌦️ Met Éireann MCP Server

> Irish weather data for your AI assistant — no API key required.

An unofficial [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server
providing weather data from [Met Éireann](https://www.met.ie), Ireland's national
meteorological service. Ask your AI assistant about Irish weather in plain English.

> **Disclaimer:** Not affiliated with or endorsed by Met Éireann. Data sourced from
> their open data feeds via [weather.apis.ie](https://weather.apis.ie).

---

## Example Prompts

> *"What's the weather forecast for Galway this weekend?"*
> *"Are there any weather warnings active in Ireland right now?"*
> *"Give me the farming forecast for this week."*
> *"What's the sea crossing forecast for Dublin to Holyhead?"*
> *"What's the national weather outlook for the next few days?"*

---

## Tools

| Tool | Description |
|------|-------------|
| `get_forecast` | Detailed point forecast by latitude/longitude (up to 10 days) |
| `get_county_forecast` | 4-day min/max forecast for any Irish county |
| `get_warnings` | Active Met Éireann weather warnings with severity level |
| `get_national_forecast` | Today's national forecast and extended outlook |
| `get_regional_forecast` | Forecast for Connacht, Leinster, Munster, Ulster, or Dublin |
| `get_todays_weather` | Live hourly observations from a named weather station |
| `get_coastal_forecast` | Coastal reports and sea crossing forecasts |
| `get_farming_forecast` | Farming commentary — rain outlook and drying conditions |
| `get_station_details` | List available weather station names for observations queries |

---

## Quick Start

### Prerequisites

- Node.js 18+
- Claude Desktop (or any MCP-compatible client)

### Install

```bash
git clone https://github.com/YOUR_USERNAME/Met-Eireann-MCP-Server
cd Met-Eireann-MCP-Server
npm install
npm run build
```

### Configure Claude Desktop

Add to your `claude_desktop_config.json`
(`~/Library/Application Support/Claude/` on Mac, `%APPDATA%\Claude\` on Windows):

```json
{
  "mcpServers": {
    "met-eireann": {
      "command": "node",
      "args": ["/absolute/path/to/Met-Eireann-MCP-Server/dist/index.js"]
    }
  }
}
```

Restart Claude Desktop. The weather tools will be available immediately.

---

## No API Key Required

All data comes from Met Éireann's public open data feeds. No account, no signup,
no rate limit concerns for normal use.

---

## Data Sources

- **Forecasts & observations:** [weather.apis.ie](https://weather.apis.ie) — a
  community GraphQL wrapper around Met Éireann's open XML feeds
- **Original data:** [met.ie open data](https://www.met.ie/climate/available-data/historical-data)

Weather warnings are included in relevant tool responses in accordance with the
Met Éireann open data licence.

---

## Development

```bash
npm run dev    # Run with hot reload (tsx)
npm run build  # Compile TypeScript to dist/
npm run start  # Run compiled server
```

---

## Roadmap

- [x] Project setup
- [x] `get_forecast` — point forecast by coordinates
- [x] `get_county_forecast` — county-level forecast
- [x] `get_warnings` — active weather warnings
- [x] `get_national_forecast` — national forecast + outlook
- [x] `get_regional_forecast` — regional forecasts
- [x] `get_todays_weather` — live station observations
- [x] `get_coastal_forecast` — coastal and sea crossing reports
- [x] `get_farming_forecast` — farming commentary
- [x] `get_station_details` — station name discovery

---

## Contributing

PRs welcome. Open an issue first for anything beyond small fixes.

---

## Licence

MIT
