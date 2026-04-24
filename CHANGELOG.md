# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-04-24

- Bootstrapped the Node.js + TypeScript MCP server project.
- Added shared GraphQL API helper with centralized error handling.
- Implemented MCP tools:
  - `get_forecast`
  - `get_county_forecast`
  - `get_warnings`
  - `get_national_forecast`
  - `get_regional_forecast`
  - `get_todays_weather`
  - `get_coastal_forecast`
  - `get_farming_forecast`
  - `get_station_details`
- Added basic tests for validation and GraphQL helper behavior.
- Added baseline project config (`package.json`, `tsconfig.json`, `.gitignore`).
