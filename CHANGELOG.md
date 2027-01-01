# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

### Added
- Pull request template, issue forms, `SECURITY.md` and `AGENTS.md`.

### Changed
- `pytest` runs offline by default; use `pytest -m integration` for the live tests.
- Rewrite the contributor guide, and document installing from GitHub because the
  package is not on PyPI yet.

### Fixed
- Distinguish an unavailable Weather Warnings feed from an empty one.
- Show warning descriptions as plain text and keep each warning's detail link.
- Resolve and validate startup settings before creating the forecast service.
- Apply the hosted cache TTL when streamable-http is selected through the CLI.
- Close the upstream HTTP client on server exit and avoid creating it during import.
- Keep dependency installs on MCP SDK 1.x, which provides the FastMCP API used
  by this server; SDK 2.x requires a separate migration.
- Apply one per-session quota across every MCP Tool, including `api_status`, on
  stdio and streamable-http; distinct request IDs no longer bypass limits.
- Share an anonymous quota when session identity is unavailable, release calls at
  the configured window boundary, and reclaim inactive client records on later calls.
- Add MCP-facing regression coverage for both Transports, upstream blocking,
  client isolation, expiry, anonymous fallback, and inactive-record cleanup.
- Show precipitation and symbols with their Forecast Period boundaries, including
  overlapping periods and those without a matching instant reading.
- Display precipitation without rounding it to one decimal place.

## [0.3.0] - 2026-12-28

### Added
- Real weather warnings via the official Met Éireann RSS feed (`get_weather_alerts`)
- Per-client sliding-window rate limiting (`RATE_LIMIT_PER_CLIENT`, default 30/min)
- Ireland bounding-box validation on `get_weather` (lat 51.4–55.5, lon −10.6–−5.9)
- Licence-mandated warnings line prepended to every forecast response
- Transport selection: stdio default, `--transport streamable-http` or `MCP_TRANSPORT` env var
- Per-instance cache in `ForecastService`, configurable via `CACHE_TTL_SECONDS` / `CACHE_MAX_ENTRIES`
- Full forecast range returned (no 24-entry truncation)
- `GLOSSARY.md` and three ADRs under `docs/adr/`
- Integration smoke tests (`pytest -m integration`)
- Ruff (lint + format), mypy, pre-commit hooks
- GitHub Actions CI and OIDC PyPI publish workflow
- Dockerfile for hosted deployments

### Changed
- Console script entry point: `met-eireann-mcp` now calls `main:main`
- `main.py` included in the wheel (`py-modules`)
- Tool descriptions no longer say "24-hour"
- Cache TTL defaults to 1800s in hosted (streamable-http) mode, 600s otherwise

### Fixed
- Test fixture XML: `product class="pointData"` (was `pointforecast`)

### Removed
- Legacy TypeScript artifacts (`dist/`, `node_modules/`)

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
