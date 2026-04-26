"""MCP tool registrations for the Met Éireann server."""

from mcp.server.fastmcp import FastMCP

from src.services.forecast_service import ForecastService

_service = ForecastService()


def register_tools(mcp: FastMCP) -> None:
    """Attach all Met Éireann MCP tools to the given FastMCP instance."""

    @mcp.tool()
    def get_weather(lat: float, lon: float) -> str:
        """Get the Met Éireann 24-hour weather forecast for any lat/lon coordinate.

        Returns hourly temperature, wind speed/direction, humidity, pressure,
        cloud cover, and precipitation in plain text suitable for an LLM.
        Uses the official Met Éireann Open Access Forecast API.
        """
        return _service.get_point_forecast(lat, lon)

    @mcp.tool()
    def get_dublin_weather() -> str:
        """Get the current Met Éireann 24-hour forecast for Dublin, Ireland (53.3498, -6.2603)."""
        return _service.get_dublin_forecast()

    @mcp.tool()
    def get_forecast_by_city(city: str) -> str:
        """Get the Met Éireann 24-hour forecast for a named Irish city or county.

        Supported locations include Dublin, Cork, Galway, Limerick, Waterford,
        Kilkenny, Sligo, Wexford, Drogheda, Dundalk, Tralee, Ennis, Athlone,
        Letterkenny, Mullingar, Belmullet, Malin Head, Shannon, Rosslare,
        Valentia, and all 26 counties.
        """
        return _service.get_city_forecast(city)

    @mcp.tool()
    def get_weather_alerts() -> str:
        """Get guidance on active Met Éireann weather warnings.

        Note: The Open Access point forecast API does not include alert data.
        This tool directs users to the official warnings page.
        """
        return (
            "Weather warnings are published by Met Éireann separately from the "
            "point forecast API. To check current alerts:\n"
            "- Web: https://www.met.ie/forecasts/national-forecasts/weather-warnings\n"
            "- RSS feed available on the same page.\n\n"
            "Warnings use a colour-coded system: Yellow (be aware), "
            "Orange (be prepared), Red (take action)."
        )

    @mcp.tool()
    def api_status() -> str:
        """Check connectivity to the Met Éireann Open Access Forecast API.

        Sends a test request to the locationforecast endpoint using Dublin
        coordinates and reports whether the API is reachable.
        """
        result = _service.health_check()
        if result["status"] == "ok":
            return f"Met Éireann API is online.\nEndpoint: {result['endpoint']}"
        return (
            f"Met Éireann API is currently unavailable.\n"
            f"Endpoint: {result['endpoint']}\n"
            f"Detail: {result.get('detail', 'unknown error')}"
        )
