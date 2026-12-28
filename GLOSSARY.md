# Met Éireann MCP Server

Domain language for the Met Éireann MCP Server — an MCP server exposing Irish weather
forecasts from the official Met Éireann Open Access Forecast API to AI assistants.

## Language

**Point Forecast**:
A weather forecast for a single geographic coordinate (latitude/longitude), returned
as XML by the Met Éireann locationforecast API and parsed into hourly or 6-hourly entries.
_Avoid_: weather, forecast (alone), prediction

**Forecast Period**:
A time range within a Point Forecast where from != to, carrying precipitation and weather
symbol data. Contrasts with instant entries (from == to) that carry temperature, wind, etc.
_Avoid_: time slot, interval, block

**Weather Warning**:
An official colour-coded alert (Yellow, Orange, Red) published by Met Éireann separately
from the Point Forecast API. Must be referenced alongside any forecast output per the
open data licence.
_Avoid_: alert (alone), advisory, watch

**Location**:
A named place in Ireland mapped to a (latitude, longitude) pair in the city registry,
or an arbitrary coordinate supplied directly by the caller.
_Avoid_: place, spot, area, city (when it may be a county)

**MCP Tool**:
A function exposed to AI assistants via the Model Context Protocol. Each tool returns
plain readable text, never raw XML or structured data.
_Avoid_: endpoint, handler, command

**Transport**:
The communication protocol between the MCP server and its client — either stdio
(local, for Claude Desktop) or streamable-http (remote, for hosted deployments).
_Avoid_: protocol (alone), connection, mode

**Cache TTL**:
The time-to-live for a cached forecast response, after which the next request triggers a
fresh upstream call. Configurable via environment; longer in hosted mode.
_Avoid_: expiry, timeout (ambiguous with HTTP timeout)
