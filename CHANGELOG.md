# Changelog

All notable changes to this project are documented in this file.

## [0.2.0] - 2026-04-26

Full rewrite from TypeScript/GraphQL to Python + official Met Éireann Open Access API.

### Changed
- **Runtime:** Node.js + TypeScript → Python 3.11+
- **Data source:** community GraphQL wrapper (`weather.apis.ie`) → official Met Éireann Open Access API (`http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast`)
- **Response format:** JSON (GraphQL) → XML (Met.no locationforecast 1.9), parsed with `xml.etree.ElementTree`

### Added
- `src/clients/met_eireann.py` — HTTP client with timeout, exponential backoff retries, rate limiting, and User-Agent header
- `src/services/forecast_service.py` — XML parsing, TTL caching (10 min / 256 entries), LLM-friendly formatting, 40-location registry covering all 26 counties
- `src/tools/weather_tools.py` — MCP tool registrations (`get_weather`, `get_dublin_weather`, `get_forecast_by_city`, `get_weather_alerts`, `api_status`)
- `main.py` — FastMCP server entry point with structured logging
- `pyproject.toml` — replaces `package.json` / `tsconfig.json`
- `tests/test_client.py` — client unit tests: retries, timeouts, bad XML, health check
- `tests/test_service.py` — service tests: XML parsing, caching, city lookup, county registry
- `tests/test_tools.py` — tool tests: delegation, error strings, regression suite

### Removed
- All TypeScript source files (`src/**/*.ts`)
- Compiled output (`dist/`)
- `package.json`, `package-lock.json`, `tsconfig.json`, `node_modules/`
- Broken GraphQL-based tools: `get_forecast` (upstream dead), all county/regional/national/coastal/farming/todaysWeather GraphQL wrappers

## [0.1.0] - 2026-04-24

- Bootstrapped the Node.js + TypeScript MCP server project.
- Added shared GraphQL API helper with centralized error handling.
- Implemented MCP tools: `get_forecast`, `get_county_forecast`, `get_warnings`, `get_national_forecast`, `get_regional_forecast`, `get_todays_weather`, `get_coastal_forecast`, `get_farming_forecast`, `get_station_details`.
- Added basic tests for validation and GraphQL helper behavior.
