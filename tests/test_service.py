"""Tests for ForecastService — XML parsing, caching, city lookup."""

from unittest.mock import MagicMock
from xml.etree import ElementTree as ET

import pytest

from src.services.forecast_service import (
    ForecastService,
    IRISH_LOCATIONS,
    _parse_xml,
    _format_forecasts,
)

_FULL_XML = """<?xml version="1.0"?>
<weatherdata>
  <product class="pointforecast">
    <time datatype="forecast" from="2026-04-26T12:00:00Z" to="2026-04-26T12:00:00Z">
      <location altitude="10" latitude="53.35" longitude="-6.26">
        <temperature id="TTT" unit="celsius" value="14.2"/>
        <windSpeed id="ff" mps="6.1" beaufort="4" name="Moderate breeze"/>
        <windDirection id="dd" deg="220.0" name="SW"/>
        <windGust id="ff_gust" mps="9.3"/>
        <humidity value="75.0" unit="percent"/>
        <pressure id="pr" unit="hPa" value="1015.0"/>
        <cloudiness id="NN" percent="60.0"/>
        <dewpointTemperature id="TD" unit="celsius" value="9.8"/>
      </location>
    </time>
    <time datatype="forecast" from="2026-04-26T12:00:00Z" to="2026-04-26T13:00:00Z">
      <location altitude="10" latitude="53.35" longitude="-6.26">
        <precipitation unit="mm" value="0.2"/>
        <symbol id="LightRain" number="9"/>
      </location>
    </time>
  </product>
</weatherdata>"""


# ---------------------------------------------------------------------------
# XML parsing
# ---------------------------------------------------------------------------

def test_parse_xml_returns_instant_and_period():
    root = ET.fromstring(_FULL_XML)
    forecasts = _parse_xml(root)
    instant = [f for f in forecasts if not f["is_period"]]
    periods = [f for f in forecasts if f["is_period"]]
    assert len(instant) == 1
    assert len(periods) == 1


def test_parse_xml_extracts_temperature():
    root = ET.fromstring(_FULL_XML)
    instant = [f for f in _parse_xml(root) if not f["is_period"]]
    assert instant[0]["temperature_c"] == pytest.approx(14.2)


def test_parse_xml_extracts_wind():
    root = ET.fromstring(_FULL_XML)
    instant = [f for f in _parse_xml(root) if not f["is_period"]]
    entry = instant[0]
    assert entry["wind_mps"] == pytest.approx(6.1)
    assert entry["wind_dir"] == "SW"
    assert entry["wind_name"] == "Moderate breeze"
    assert entry["gust_mps"] == pytest.approx(9.3)


def test_parse_xml_extracts_humidity_pressure_cloud():
    root = ET.fromstring(_FULL_XML)
    instant = [f for f in _parse_xml(root) if not f["is_period"]]
    entry = instant[0]
    assert entry["humidity_pct"] == pytest.approx(75.0)
    assert entry["pressure_hpa"] == pytest.approx(1015.0)
    assert entry["cloud_pct"] == pytest.approx(60.0)


def test_parse_xml_extracts_precipitation_and_symbol():
    root = ET.fromstring(_FULL_XML)
    periods = [f for f in _parse_xml(root) if f["is_period"]]
    assert periods[0]["precip_mm"] == pytest.approx(0.2)
    assert periods[0]["symbol"] == "LightRain"


def test_parse_xml_missing_product_returns_empty():
    root = ET.fromstring("<weatherdata/>")
    assert _parse_xml(root) == []


def test_format_forecasts_contains_key_fields():
    root = ET.fromstring(_FULL_XML)
    text = _format_forecasts(_parse_xml(root))
    assert "14.2°C" in text
    assert "SW" in text
    assert "1015" in text
    assert "0.2 mm" in text
    assert "LightRain" in text


def test_format_forecasts_empty_returns_message():
    assert _format_forecasts([]) == "No forecast data available."


# ---------------------------------------------------------------------------
# ForecastService
# ---------------------------------------------------------------------------

def _make_service_with_mock_xml(xml_text: str) -> ForecastService:
    root = ET.fromstring(xml_text)
    mock_client = MagicMock()
    mock_client.get_point_forecast.return_value = root
    mock_client.health_check.return_value = {"status": "ok", "endpoint": "http://example.com"}
    return ForecastService(client=mock_client)


def test_get_point_forecast_returns_string():
    svc = _make_service_with_mock_xml(_FULL_XML)
    result = svc.get_point_forecast(53.35, -6.26)
    assert isinstance(result, str)
    assert "14.2°C" in result


def test_get_dublin_forecast_uses_dublin_coords():
    mock_client = MagicMock()
    mock_client.get_point_forecast.return_value = ET.fromstring(_FULL_XML)
    svc = ForecastService(client=mock_client)
    svc.get_dublin_forecast()
    call_args = mock_client.get_point_forecast.call_args
    lat, lon = call_args[0]
    assert lat == pytest.approx(53.3498, abs=0.001)
    assert lon == pytest.approx(-6.2603, abs=0.001)


def test_get_city_forecast_known_city():
    svc = _make_service_with_mock_xml(_FULL_XML)
    result = svc.get_city_forecast("cork")
    assert "14.2°C" in result


def test_get_city_forecast_case_insensitive():
    svc = _make_service_with_mock_xml(_FULL_XML)
    assert "14.2°C" in svc.get_city_forecast("DUBLIN")


def test_get_city_forecast_unknown_city():
    mock_client = MagicMock()
    svc = ForecastService(client=mock_client)
    result = svc.get_city_forecast("atlantis")
    assert "Unknown location" in result
    assert "Available locations" in result
    mock_client.get_point_forecast.assert_not_called()


def test_get_point_forecast_connection_error_returns_string():
    mock_client = MagicMock()
    mock_client.get_point_forecast.side_effect = ConnectionError("unreachable")
    svc = ForecastService(client=mock_client)
    # Use unique coords so the module-level cache cannot return a previous result.
    result = svc.get_point_forecast(1.0, 1.0)
    assert "unreachable" in result.lower()


def test_get_point_forecast_caches_result():
    mock_client = MagicMock()
    mock_client.get_point_forecast.return_value = ET.fromstring(_FULL_XML)
    svc = ForecastService(client=mock_client)
    # Use unique coords to guarantee a cold-cache starting state.
    svc.get_point_forecast(2.0, 2.0)
    svc.get_point_forecast(2.0, 2.0)
    assert mock_client.get_point_forecast.call_count == 1


def test_health_check_delegates_to_client():
    mock_client = MagicMock()
    mock_client.health_check.return_value = {"status": "ok", "endpoint": "http://x"}
    svc = ForecastService(client=mock_client)
    result = svc.health_check()
    assert result["status"] == "ok"


# ---------------------------------------------------------------------------
# Location registry
# ---------------------------------------------------------------------------

def test_all_26_counties_have_coords():
    counties = [
        "carlow", "cavan", "clare", "cork", "donegal", "dublin", "galway",
        "kerry", "kildare", "kilkenny", "laois", "leitrim", "limerick",
        "longford", "louth", "mayo", "meath", "monaghan", "offaly",
        "roscommon", "sligo", "tipperary", "waterford", "westmeath",
        "wexford", "wicklow",
    ]
    for county in counties:
        assert county in IRISH_LOCATIONS, f"Missing county: {county}"


def test_location_coords_are_valid():
    for name, (lat, lon) in IRISH_LOCATIONS.items():
        assert -90 <= lat <= 90, f"{name}: bad latitude {lat}"
        assert -180 <= lon <= 180, f"{name}: bad longitude {lon}"
