"""Tests for MCP tool wrappers — input validation and response shape."""

from unittest.mock import MagicMock

import pytest

from src.tools.weather_tools import register_tools
from tests.test_service import _make_service_with_mock_xml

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
    """Collect registered tool functions with an injected service."""

    def __init__(self, svc) -> None:
        self.tools: dict = {}
        fake_mcp = type(
            "FakeMCP",
            (),
            {"tool": lambda self_: lambda fn: self.tools.update({fn.__name__: fn}) or fn},
        )()
        register_tools(fake_mcp, svc)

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
    result = h["get_weather"](lat=53.35, lon=-6.26)
    svc.get_point_forecast.assert_called_once_with(53.35, -6.26)
    assert result == _SAMPLE_FORECAST


def test_get_weather_keeps_hourly_and_six_hourly_periods():
    service = _make_service_with_mock_xml("""
    <weatherdata><product class="pointData">
      <time from="2026-12-30T12:00:00Z" to="2026-12-30T18:00:00Z">
        <location><precipitation value="2.45"/><symbol id="Rain"/></location>
      </time>
      <time from="2026-12-30T12:00:00Z" to="2026-12-30T13:00:00Z">
        <location><precipitation value="0.12"/><symbol id="LightRain"/></location>
      </time>
    </product></weatherdata>""")
    tools = _collect_tools(service)
    result = tools["get_weather"](lat=53.35, lon=-6.26)

    assert "Period Wed 30 Dec 12:00-13:00 UTC | Precip: 0.12 mm | Symbol: LightRain" in result
    assert "Period Wed 30 Dec 12:00-18:00 UTC | Precip: 2.45 mm | Symbol: Rain" in result


def test_get_weather_returns_string():
    h = _collect_tools(_mock_service())
    assert isinstance(h["get_weather"](lat=0.0, lon=0.0), str)


# ---------------------------------------------------------------------------
# get_dublin_weather
# ---------------------------------------------------------------------------


def test_get_dublin_weather_delegates():
    svc = _mock_service()
    h = _collect_tools(svc)
    result = h["get_dublin_weather"]()
    svc.get_dublin_forecast.assert_called_once()
    assert result == _SAMPLE_FORECAST


# ---------------------------------------------------------------------------
# get_forecast_by_city
# ---------------------------------------------------------------------------


def test_get_forecast_by_city_delegates():
    svc = _mock_service()
    h = _collect_tools(svc)
    result = h["get_forecast_by_city"](city="Cork")
    svc.get_city_forecast.assert_called_once_with("Cork")
    assert result == _SAMPLE_FORECAST


def test_get_forecast_by_city_unknown_returns_error_string():
    svc = _mock_service()
    svc.get_city_forecast.return_value = "Unknown location 'atlantis'."
    h = _collect_tools(svc)
    result = h["get_forecast_by_city"](city="atlantis")
    assert "Unknown" in result


# ---------------------------------------------------------------------------
# get_weather_alerts
# ---------------------------------------------------------------------------


def test_get_weather_alerts_delegates_to_service():
    svc = _mock_service()
    h = _collect_tools(svc)
    result = h["get_weather_alerts"]()
    svc.get_weather_alerts.assert_called_once()
    assert "Yellow" in result
    assert "met.ie/warnings" in result


def test_get_weather_alerts_returns_string_on_error():
    svc = _mock_service()
    svc.get_weather_alerts.return_value = (
        "Could not fetch warnings. Check https://www.met.ie/warnings"
    )
    h = _collect_tools(svc)
    result = h["get_weather_alerts"]()
    assert isinstance(result, str)
    assert "met.ie" in result


# ---------------------------------------------------------------------------
# api_status
# ---------------------------------------------------------------------------


def test_api_status_ok():
    h = _collect_tools(_mock_service())
    result = h["api_status"]()
    assert "online" in result.lower()
    assert "openaccess.pf.api.met.ie" in result


def test_api_status_error():
    svc = _mock_service()
    svc.health_check.return_value = {
        "status": "error",
        "endpoint": "http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast",
        "detail": "Connection refused",
    }
    h = _collect_tools(svc)
    result = h["api_status"]()
    assert "unavailable" in result.lower()
    assert "Connection refused" in result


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
    result = h[tool_name](**kwargs)
    assert isinstance(result, str)
    assert len(result) > 0
