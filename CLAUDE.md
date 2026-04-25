# Met Éireann MCP Server — CLAUDE.md

## Project Overview

A Model Context Protocol (MCP) server exposing Irish weather data from Met Éireann
to AI assistants. Zero auth required — all data is from public open data feeds via
the `weather.apis.ie` GraphQL wrapper.

Users can ask their AI things like:
- "What's the weather forecast for Dublin this weekend?"
- "Are there any weather warnings active in Ireland right now?"
- "What's the farming forecast this week?"
- "Is there a sea crossing forecast for Dublin to Holyhead?"

## Data Source

All data flows through one GraphQL endpoint:

```
https://weather.apis.ie/weather/api
```

This is a community-built GraphQL wrapper around Met Éireann's official open data
XML feeds. No API key required. No user signup needed.

Original Met Éireann open data: https://www.met.ie/climate/available-data/historical-data

**Licence note:** Met Éireann open data licence requires that weather warnings are
displayed alongside any forecast data. Handle this in tool descriptions.

## Tech Stack

- **Runtime:** Node.js (TypeScript)
- **MCP SDK:** `@modelcontextprotocol/sdk`
- **HTTP client:** native `fetch` (Node 18+)
- **Build:** `tsc`
- **Dev runner:** `tsx`
- **Package manager:** `npm`

## Project Structure

```
Met-Eireann-MCP-Server/
├── src/
│   ├── index.ts              # MCP server entry point, tool registration
│   ├── tools/
│   │   ├── forecast.ts       # Point forecast by lat/long
│   │   ├── countyForecast.ts # Forecast by county name
│   │   ├── warnings.ts       # Active weather warnings
│   │   ├── regional.ts       # Regional forecast (Connacht, Leinster, etc.)
│   │   ├── national.ts       # National forecast + outlook
│   │   ├── todaysWeather.ts  # Current day observations by station
│   │   ├── coastal.ts        # Coastal and sea crossing reports
│   │   └── farming.ts        # Farming commentary
│   ├── api/
│   │   └── graphql.ts        # Single reusable GraphQL fetch helper
│   └── types.ts              # Shared TypeScript types
├── CLAUDE.md
├── README.md
├── package.json
└── tsconfig.json
```

## GraphQL Helper Pattern

All tools must use the shared helper — never inline fetch calls:

```typescript
// src/api/graphql.ts
export async function query<T>(gql: string): Promise<T> {
  const res = await fetch("https://weather.apis.ie/weather/api", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: gql }),
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const json = await res.json();
  if (json.errors) throw new Error(json.errors[0].message);
  return json.data as T;
}
```

## MCP Tools to Implement

### Phase 1 (MVP)

| Tool | Description | Key API fields |
|------|-------------|----------------|
| `get_forecast` | Point forecast by lat/long (up to 240h) | `forecast(lat, long)` |
| `get_county_forecast` | 4-day forecast for one or more counties | `countyForecast(counties)` |
| `get_warnings` | Active weather warnings with colour codes | `warning` |
| `get_national_forecast` | Today's national forecast + outlook summary | `nationalForecast` |
| `get_regional_forecast` | Forecast for Connacht/Leinster/Munster/Ulster/Dublin | `regionalForecast(region)` |

### Phase 2

| Tool | Description |
|------|-------------|
| `get_todays_weather` | Hourly observations for a named station today |
| `get_coastal_forecast` | Coastal and sea crossing forecasts |
| `get_farming_forecast` | Farming commentary (rain, drying conditions) |
| `get_station_details` | List Met Éireann stations with coordinates |

## Available Counties (for countyForecast)

```
CARLOW, CAVAN, CLARE, CORK, DONEGAL, DUBLIN, GALWAY, KERRY, KILDARE,
KILKENNY, LAOIS, LEITRIM, LIMERICK, LONGFORD, LOUTH, MAYO, MEATH,
MONAGHAN, OFFALY, ROSCOMMON, SLIGO, TIPPERARY, WATERFORD, WESTMEATH,
WEXFORD, WICKLOW
```

Note: Not all counties are guaranteed to appear in webThreeDayForecast —
use `countyForecast` which is more complete.

## Available Regions (for regionalForecast)

```
CONNAUGHT | LEINSTER | MUNSTER | ULSTER | DUBLIN
```

## Available Stations (sample, for todaysWeather)

```
DUBLIN_AIRPORT, CORK_AIRPORT, SHANNON, GALWAY, VALENTIA_OBSERVATORY,
BELMULLET, MALIN_HEAD, ROCHES_POINT, SHERKIN_ISLAND, MULLINGAR, ATHENRY
```

Use `stationNames` query to get full list at runtime.

## Error Handling Rules

- Never crash the MCP server on a bad API response
- Return a human-readable error string as the tool result
- The `weather.apis.ie` wrapper can be intermittent — wrap all calls in try/catch
- If data fields are null/undefined, return graceful "data unavailable" messages

## Code Style

- TypeScript strict mode
- Each tool in its own file under `src/tools/`
- All GraphQL calls go through `src/api/graphql.ts` only
- Tool input validation before API calls (e.g. valid county name check)
- Return plain readable text from tools, not raw JSON blobs

## MCP Server Config (claude_desktop_config.json)

```json
{
  "mcpServers": {
    "met-eireann": {
      "command": "node",
      "args": ["/absolute/path/to/Met-Eireann-MCP-Server/dist/src/index.js"]
    }
  }
}
```

## Development Commands

```bash
npm install       # Install deps
npm run dev       # tsx watch mode
npm run build     # Compile to dist/
npm run start     # Run compiled server
```

## Definition of Done (MVP)

- [ ] `get_forecast` returns wind/rain/temp for a lat/long
- [ ] `get_county_forecast` works for at least Dublin and Cork
- [ ] `get_warnings` returns active warnings with colour level
- [ ] `get_national_forecast` returns today's text summary
- [ ] `get_regional_forecast` works for all 5 regions
- [ ] All tools tested end-to-end in Claude Desktop
- [ ] README with install instructions and example prompts
- [ ] Repo public on GitHub with MIT licence
