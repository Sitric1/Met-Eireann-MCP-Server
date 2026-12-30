"""Tests for ForecastService — XML parsing, caching, city lookup."""

from unittest.mock import MagicMock
from xml.etree import ElementTree as ET

import pytest

from src.services.forecast_service import (
    IRISH_LOCATIONS,
    ForecastService,
    _format_forecasts,
    _parse_xml,
)

_FULL_XML = """<?xml version="1.0"?>
<weatherdata>
  <product class="pointData">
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


def test_forecast_periods_keep_their_bounds_and_do_not_repeat_instants():
    rows = _parse_xml(ET.fromstring(_FULL_XML))
    hourly = next(row for row in rows if row["is_period"])
    six_hour = {**hourly, "to": "2026-04-26T18:00:00Z", "precip_mm": 2.4, "symbol": "Rain"}
    rows.extend([six_hour, hourly.copy()])

    text = _format_forecasts(rows)
    assert text == _format_forecasts(list(reversed(rows)))
    assert text == _format_forecasts(rows, max_entries=1)
    instant, short, long = text.splitlines()
    assert "14.2°C" in instant and "Wind:" in instant and "Precip:" not in instant
    assert "Period Sun 26 Apr 12:00-13:00 UTC" in short
    assert "0.2 mm" in short and "LightRain" in short
    assert "Period Sun 26 Apr 12:00-18:00 UTC" in long
    assert "2.4 mm" in long and "Rain" in long
    assert "Temp:" not in short + long


def test_point_forecast_preserves_periods_without_instant_readings():
    service = _make_service_with_mock_xml("""
    <weatherdata><product class="pointData">
      <time from="2026-04-26T18:00:00Z" to="2026-04-27T00:00:00Z">
        <location><symbol id="Cloud"/></location>
      </time>
      <time from="2026-04-26T17:00:00Z" to="2026-04-26T18:00:00Z">
        <location><precipitation value="0"/></location>
      </time>
    </product></weatherdata>""")

    warnings, dry, cloudy = service.get_point_forecast(53.35, -6.26).splitlines()
    assert "met.ie/warnings" in warnings
    assert "Period Sun 26 Apr 17:00-18:00 UTC" in dry and "0.0 mm" in dry
    assert "Period Sun 26 Apr 18:00 to Mon 27 Apr 00:00 UTC" in cloudy
    assert "Cloud" in cloudy and "mm" not in cloudy
    assert "Temp:" not in dry + cloudy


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
    result = svc.get_point_forecast(52.0, -8.0)
    assert "unreachable" in result.lower()


def test_get_point_forecast_caches_result():
    mock_client = MagicMock()
    mock_client.get_point_forecast.return_value = ET.fromstring(_FULL_XML)
    svc = ForecastService(client=mock_client)
    svc.get_point_forecast(52.5, -7.5)
    svc.get_point_forecast(52.5, -7.5)
    assert mock_client.get_point_forecast.call_count == 1


def test_health_check_delegates_to_client():
    mock_client = MagicMock()
    mock_client.health_check.return_value = {"status": "ok", "endpoint": "http://x"}
    svc = ForecastService(client=mock_client)
    result = svc.health_check()
    assert result["status"] == "ok"


# ---------------------------------------------------------------------------
# Cache: per-instance, env-configurable
# ---------------------------------------------------------------------------


def test_cache_is_per_instance():
    """Two ForecastService instances must not share a cache."""
    mock_client_a = MagicMock()
    mock_client_a.get_point_forecast.return_value = ET.fromstring(_FULL_XML)
    mock_client_b = MagicMock()
    mock_client_b.get_point_forecast.return_value = ET.fromstring(_FULL_XML)

    svc_a = ForecastService(client=mock_client_a)
    svc_b = ForecastService(client=mock_client_b)

    svc_a.get_point_forecast(53.35, -6.26)
    svc_b.get_point_forecast(53.35, -6.26)

    assert mock_client_a.get_point_forecast.call_count == 1
    assert mock_client_b.get_point_forecast.call_count == 1


def test_cache_ttl_from_env(monkeypatch):
    monkeypatch.setenv("CACHE_TTL_SECONDS", "120")
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    svc = ForecastService(client=MagicMock())
    assert svc._cache.ttl == 120


def test_cache_maxsize_from_env(monkeypatch):
    monkeypatch.setenv("CACHE_MAX_ENTRIES", "42")
    svc = ForecastService(client=MagicMock())
    assert svc._cache.maxsize == 42


def test_default_ttl_stdio(monkeypatch):
    monkeypatch.delenv("CACHE_TTL_SECONDS", raising=False)
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    svc = ForecastService(client=MagicMock())
    assert svc._cache.ttl == 600


def test_default_ttl_hosted(monkeypatch):
    monkeypatch.delenv("CACHE_TTL_SECONDS", raising=False)
    monkeypatch.setenv("MCP_TRANSPORT", "streamable-http")
    svc = ForecastService(client=MagicMock())
    assert svc._cache.ttl == 1800


def test_explicit_params_override_env(monkeypatch):
    monkeypatch.setenv("CACHE_TTL_SECONDS", "999")
    monkeypatch.setenv("CACHE_MAX_ENTRIES", "10")
    svc = ForecastService(client=MagicMock(), cache_ttl=300, cache_maxsize=64)
    assert svc._cache.ttl == 300
    assert svc._cache.maxsize == 64


# ---------------------------------------------------------------------------
# Ireland bounding box validation
# ---------------------------------------------------------------------------


def test_get_point_forecast_outside_ireland_returns_error():
    mock_client = MagicMock()
    svc = ForecastService(client=mock_client)
    result = svc.get_point_forecast(40.7128, -74.0060)  # New York
    assert "Ireland" in result
    mock_client.get_point_forecast.assert_not_called()


def test_get_point_forecast_inside_ireland_works():
    svc = _make_service_with_mock_xml(_FULL_XML)
    result = svc.get_point_forecast(53.3498, -6.2603)  # Dublin
    assert "14.2" in result


def test_bounding_box_edges():
    """Coordinates at the edges of the box should be accepted."""
    svc = _make_service_with_mock_xml(_FULL_XML)
    # Southwest corner
    svc.get_point_forecast(51.4, -10.6)
    # Northeast corner
    svc.get_point_forecast(55.5, -5.9)


# ---------------------------------------------------------------------------
# Full forecast range (no 24-entry cap)
# ---------------------------------------------------------------------------


def test_format_forecasts_no_truncation_at_24():
    """All instant entries should appear in output, not just the first 24."""
    times = []
    for i in range(30):
        ts = f"2026-04-26T{i:02d}:00:00Z"
        times.append(
            f'<time datatype="forecast" from="{ts}" to="{ts}">'
            f'<location><temperature unit="celsius" value="{10 + i}"/></location></time>'
        )
    xml = f'<weatherdata><product class="pointData">{"".join(times)}</product></weatherdata>'
    root = ET.fromstring(xml)
    text = _format_forecasts(_parse_xml(root))
    # All 30 entries should be present
    assert "29" in text  # temperature 10+29-10 = 29 for the last entry
    assert text.count("Temp:") == 30


# ---------------------------------------------------------------------------
# Licence warnings line
# ---------------------------------------------------------------------------


def test_forecast_includes_warnings_line():
    svc = _make_service_with_mock_xml(_FULL_XML)
    result = svc.get_point_forecast(53.3498, -6.2603)
    assert "met.ie/warnings" in result.lower()
    assert result.index("met.ie/warnings") < result.index("14.2")  # warnings before forecast


# ---------------------------------------------------------------------------
# Weather alerts (RSS)
# ---------------------------------------------------------------------------

_RSS_XML = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Met Éireann Weather Warnings</title>
    <item>
      <title>Yellow Warning: Wind - Dublin</title>
      <description>Strong winds expected in Dublin.</description>
      <link>https://www.met.ie/warnings/yellow-wind-dublin</link>
      <pubDate>Mon, 28 Dec 2026 08:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Orange Warning: Rain - Kerry</title>
      <description>Heavy rain expected in Kerry.</description>
      <link>https://www.met.ie/warnings/orange-rain-kerry</link>
      <pubDate>Mon, 28 Dec 2026 09:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

_EMPTY_RSS_XML = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Met Éireann Weather Warnings</title>
  </channel>
</rss>"""


def test_get_weather_alerts_with_warnings():
    mock_client = MagicMock()
    mock_client.get_warnings_rss.return_value = ET.fromstring(_RSS_XML)
    svc = ForecastService(client=mock_client)
    result = svc.get_weather_alerts()
    assert "Yellow" in result
    assert "Orange" in result
    assert "Dublin" in result
    assert "Kerry" in result


def test_get_weather_alerts_no_active_warnings():
    mock_client = MagicMock()
    mock_client.get_warnings_rss.return_value = ET.fromstring(_EMPTY_RSS_XML)
    svc = ForecastService(client=mock_client)
    result = svc.get_weather_alerts()
    assert "no active" in result.lower() or "none" in result.lower()


def test_get_weather_alerts_feed_unreachable_falls_back():
    mock_client = MagicMock()
    mock_client.get_warnings_rss.side_effect = ConnectionError("rss down")
    svc = ForecastService(client=mock_client)
    result = svc.get_weather_alerts()
    assert "met.ie" in result.lower()  # fallback includes the warnings URL


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------


def test_rate_limiter_allows_under_limit():
    from src.services.forecast_service import RateLimiter

    rl = RateLimiter(max_calls=3, window_seconds=60)
    assert rl.allow("client-a") is True
    assert rl.allow("client-a") is True
    assert rl.allow("client-a") is True


def test_rate_limiter_blocks_over_limit():
    from src.services.forecast_service import RateLimiter

    rl = RateLimiter(max_calls=2, window_seconds=60)
    assert rl.allow("client-a") is True
    assert rl.allow("client-a") is True
    assert rl.allow("client-a") is False


def test_rate_limiter_tracks_clients_independently():
    from src.services.forecast_service import RateLimiter

    rl = RateLimiter(max_calls=1, window_seconds=60)
    assert rl.allow("client-a") is True
    assert rl.allow("client-b") is True
    assert rl.allow("client-a") is False


def test_rate_limiter_window_expires(monkeypatch):
    from src.services.forecast_service import RateLimiter

    rl = RateLimiter(max_calls=1, window_seconds=60)
    assert rl.allow("client-a") is True
    assert rl.allow("client-a") is False
    # Advance time past the window by patching the module's time.monotonic
    import src.services.forecast_service as fs

    original = fs.time.monotonic
    monkeypatch.setattr(fs.time, "monotonic", lambda: original() + 61)
    assert rl.allow("client-a") is True


# ---------------------------------------------------------------------------
# Location registry
# ---------------------------------------------------------------------------


def test_all_26_counties_have_coords():
    counties = [
        "carlow",
        "cavan",
        "clare",
        "cork",
        "donegal",
        "dublin",
        "galway",
        "kerry",
        "kildare",
        "kilkenny",
        "laois",
        "leitrim",
        "limerick",
        "longford",
        "louth",
        "mayo",
        "meath",
        "monaghan",
        "offaly",
        "roscommon",
        "sligo",
        "tipperary",
        "waterford",
        "westmeath",
        "wexford",
        "wicklow",
    ]
    for county in counties:
        assert county in IRISH_LOCATIONS, f"Missing county: {county}"


def test_location_coords_are_valid():
    for name, (lat, lon) in IRISH_LOCATIONS.items():
        assert -90 <= lat <= 90, f"{name}: bad latitude {lat}"
        assert -180 <= lon <= 180, f"{name}: bad longitude {lon}"
