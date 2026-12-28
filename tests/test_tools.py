"""Tests for MCP tool wrappers — input validation and response shape."""

from unittest.mock import MagicMock, patch

import pytest

from src.tools.weather_tools import register_tools

_SAMPLE_FORECAST = (
    "Sat 26 Apr 12:00 UTC | Temp: 14.2°C | Humidity: 75% | Wind: 22 km/h SW (Moderate breeze)"
)


def _mock_service():
    svc = MagicMock()
    svc.get_point_forecast.return_value = _SAMPLE_FORECAST
    svc.get_dublin_forecast.return_value = _SAMPLE_FORECAST
    svc.get_city_forecast.return_value = _SAMPLE_FORECAST
    svc.get_weather_alerts.return_value = (
        "Active Met Éireann weather warnings (1):\n"
        "- Yellow Warning: Wind - Dublin: Strong winds expected.\n"
        "Full details: https://www.met.ie/warnings"
    )
    svc.check_rate_limit.return_value = None
    svc.health_check.return_value = {
        "status": "ok",
        "endpoint": "http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast",
    }
    return svc


class _Harness:
    """Keeps a patch alive for the lifetime of the test."""

    def __init__(self, svc) -> None:
        self._patcher = patch("src.tools.weather_tools._service", svc)
        self._patcher.start()
        self.tools: dict = {}
        fake_mcp = type(
            "FakeMCP",
            (),
            {"tool": lambda self_: lambda fn: self.tools.update({fn.__name__: fn}) or fn},
        )()
        register_tools(fake_mcp)

    def stop(self):
        self._patcher.stop()

    def __getitem__(self, name):
        return self.tools[name]


def _collect_tools(svc) -> "_Harness":
    return _Harness(svc)


# ---------------------------------------------------------------------------
# get_weather
# ---------------------------------------------------------------------------


def test_get_weather_calls_service_with_coords():
    svc = _mock_service()
    h = _collect_tools(svc)
    try:
        result = h["get_weather"](lat=53.35, lon=-6.26)
        svc.get_point_forecast.assert_called_once_with(53.35, -6.26)
        assert result == _SAMPLE_FORECAST
    finally:
        h.stop()


def test_get_weather_returns_string():
    h = _collect_tools(_mock_service())
    try:
        assert isinstance(h["get_weather"](lat=0.0, lon=0.0), str)
    finally:
        h.stop()


# ---------------------------------------------------------------------------
# get_dublin_weather
# ---------------------------------------------------------------------------


def test_get_dublin_weather_delegates():
    svc = _mock_service()
    h = _collect_tools(svc)
    try:
        result = h["get_dublin_weather"]()
        svc.get_dublin_forecast.assert_called_once()
        assert result == _SAMPLE_FORECAST
    finally:
        h.stop()


# ---------------------------------------------------------------------------
# get_forecast_by_city
# ---------------------------------------------------------------------------


def test_get_forecast_by_city_delegates():
    svc = _mock_service()
    h = _collect_tools(svc)
    try:
        result = h["get_forecast_by_city"](city="Cork")
        svc.get_city_forecast.assert_called_once_with("Cork")
        assert result == _SAMPLE_FORECAST
    finally:
        h.stop()


def test_get_forecast_by_city_unknown_returns_error_string():
    svc = _mock_service()
    svc.get_city_forecast.return_value = "Unknown location 'atlantis'."
    h = _collect_tools(svc)
    try:
        result = h["get_forecast_by_city"](city="atlantis")
        assert "Unknown" in result
    finally:
        h.stop()


# ---------------------------------------------------------------------------
# get_weather_alerts
# ---------------------------------------------------------------------------


def test_get_weather_alerts_delegates_to_service():
    svc = _mock_service()
    h = _collect_tools(svc)
    try:
        result = h["get_weather_alerts"]()
        svc.get_weather_alerts.assert_called_once()
        assert "Yellow" in result
        assert "met.ie/warnings" in result
    finally:
        h.stop()


def test_get_weather_alerts_returns_string_on_error():
    svc = _mock_service()
    svc.get_weather_alerts.return_value = (
        "Could not fetch warnings. Check https://www.met.ie/warnings"
    )
    h = _collect_tools(svc)
    try:
        result = h["get_weather_alerts"]()
        assert isinstance(result, str)
        assert "met.ie" in result
    finally:
        h.stop()


# ---------------------------------------------------------------------------
# api_status
# ---------------------------------------------------------------------------


def test_api_status_ok():
    h = _collect_tools(_mock_service())
    try:
        result = h["api_status"]()
        assert "online" in result.lower()
        assert "openaccess.pf.api.met.ie" in result
    finally:
        h.stop()


def test_api_status_error():
    svc = _mock_service()
    svc.health_check.return_value = {
        "status": "error",
        "endpoint": "http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast",
        "detail": "Connection refused",
    }
    h = _collect_tools(svc)
    try:
        result = h["api_status"]()
        assert "unavailable" in result.lower()
        assert "Connection refused" in result
    finally:
        h.stop()


# ---------------------------------------------------------------------------
# Regression: tools always return str, never raise
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tool_name,kwargs",
    [
        ("get_weather", {"lat": 53.35, "lon": -6.26}),
        ("get_dublin_weather", {}),
        ("get_forecast_by_city", {"city": "Cork"}),
        ("get_weather_alerts", {}),
        ("api_status", {}),
    ],
)
def test_tools_always_return_string(tool_name, kwargs):
    h = _collect_tools(_mock_service())
    try:
        result = h[tool_name](**kwargs)
        assert isinstance(result, str)
        assert len(result) > 0
    finally:
        h.stop()
