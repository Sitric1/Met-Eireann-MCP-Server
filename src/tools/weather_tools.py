"""MCP tool registrations for the Met Éireann server."""

from mcp.server.fastmcp import Context, FastMCP

from src.services.forecast_service import ForecastService

_service = ForecastService()


def _client_key(ctx: Context | None) -> object:
    """Use the SDK session object; callers without a session share one quota."""
    if ctx is None:
        return "global"
    try:
        session = ctx.session
    except ValueError:
        return "global"
    # Keep the object itself: id(session) can be reused after a disconnect.
    return session if session is not None else "global"


def register_tools(mcp: FastMCP) -> None:
    """Attach all Met Éireann MCP tools to the given FastMCP instance."""

    @mcp.tool()
    def get_weather(lat: float, lon: float, ctx: Context | None = None) -> str:
        """Get the Met Éireann weather forecast for any lat/lon coordinate in Ireland.

        Returns hourly temperature, wind speed/direction, humidity, pressure,
        cloud cover, and precipitation in plain text suitable for an LLM.
        Uses the official Met Éireann Open Access Forecast API.
        Coordinates must be within Ireland and nearby waters.
        """
        limited = _service.check_rate_limit(_client_key(ctx))
        if limited:
            return limited
        return _service.get_point_forecast(lat, lon)

    @mcp.tool()
    def get_dublin_weather(ctx: Context | None = None) -> str:
        """Get the current Met Éireann forecast for Dublin, Ireland (53.3498, -6.2603)."""
        limited = _service.check_rate_limit(_client_key(ctx))
        if limited:
            return limited
        return _service.get_dublin_forecast()

    @mcp.tool()
    def get_forecast_by_city(city: str, ctx: Context | None = None) -> str:
        """Get the Met Éireann forecast for a named Irish city or county.

        Supported locations include Dublin, Cork, Galway, Limerick, Waterford,
        Kilkenny, Sligo, Wexford, Drogheda, Dundalk, Tralee, Ennis, Athlone,
        Letterkenny, Mullingar, Belmullet, Malin Head, Shannon, Rosslare,
        Valentia, and all 26 counties.
        """
        limited = _service.check_rate_limit(_client_key(ctx))
        if limited:
            return limited
        return _service.get_city_forecast(city)

    @mcp.tool()
    def get_weather_alerts(ctx: Context | None = None) -> str:
        """Get currently active Met Éireann weather warnings (Yellow, Orange, Red).

        Fetches the official Met Éireann warnings RSS feed and returns a
        readable summary of each active warning with links for details.
        """
        limited = _service.check_rate_limit(_client_key(ctx))
        if limited:
            return limited
        return _service.get_weather_alerts()

    @mcp.tool()
    def api_status(ctx: Context | None = None) -> str:
        """Check connectivity to the Met Éireann Open Access Forecast API.

        Sends a test request to the locationforecast endpoint using Dublin
        coordinates and reports whether the API is reachable.
        """
        limited = _service.check_rate_limit(_client_key(ctx))
        if limited:
            return limited
        result = _service.health_check()
        if result["status"] == "ok":
            return f"Met Éireann API is online.\nEndpoint: {result['endpoint']}"
        return (
            f"Met Éireann API is currently unavailable.\n"
            f"Endpoint: {result['endpoint']}\n"
            f"Detail: {result.get('detail', 'unknown error')}"
        )
