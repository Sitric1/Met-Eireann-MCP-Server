"""Tests for MCP tool wrappers — input validation and response shape."""

from unittest.mock import MagicMock

import httpx
import pytest
import respx

from src.clients.met_eireann import _WARNINGS_RSS_URL, MetEireannClient
from src.services.forecast_service import ForecastService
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


def _warnings_from_rss(xml: str, status: int = 200) -> str:
    """Call the registered MCP Tool, replacing only the upstream HTTP response."""
    with respx.mock() as router, MetEireannClient(max_retries=1) as client:
        router.get(_WARNINGS_RSS_URL).mock(return_value=httpx.Response(status, text=xml))
        tools = _collect_tools(ForecastService(client=client))
        return tools["get_weather_alerts"]()


def test_weather_warnings_keep_plain_text_and_distinct_detail_links():
    result = _warnings_from_rss("""
    <rss version="2.0"><channel>
      <title>Met Éireann Warnings</title>
      <item>
        <title>Yellow Wind</title>
        <description>&lt;p&gt;Gusts of &lt;strong&gt;90&lt;/strong&gt;&amp;nbsp;km/h.&lt;/p&gt;
          &lt;ul&gt;&lt;li&gt;Fallen branches&lt;/li&gt;&lt;li&gt;Delays&lt;/li&gt;&lt;/ul&gt;
        </description>
        <link>https://cap.met.ie/first.xml</link>
      </item>
      <item>
        <title>Yellow Wind</title>
        <description><![CDATA[<p>Wind &amp; rain.<br>Take care.</p>]]></description>
        <link>https://cap.met.ie/second.xml</link>
      </item>
    </channel></rss>""")

    assert result.count("Yellow Wind") == 2
    assert "Gusts of 90 km/h." in result
    assert "Fallen branches" in result and "Delays" in result
    assert "Wind & rain." in result and "Take care." in result
    assert "<" not in result and "&nbsp;" not in result
    assert "https://cap.met.ie/first.xml" in result
    assert "https://cap.met.ie/second.xml" in result
    assert "https://www.met.ie/warnings" in result


def test_weather_warnings_with_missing_optional_fields():
    result = _warnings_from_rss("""
    <rss><channel>
      <item><title>Orange Rain</title></item>
      <item><title> </title><description><p>Risk of <b>flooding</b>.</p></description></item>
    </channel></rss>""")
    assert "- Orange Rain" in result
    assert "- Unknown warning: Risk of flooding." in result
    assert "https://www.met.ie/warnings" in result


def test_weather_warnings_empty_feed():
    result = _warnings_from_rss(
        """<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
          <title>Met Éireann Warnings</title>
          <atom:link rel="self" href="https://www.met.ie/warningsxml/rss.xml"/>
          <description>Official Weather Warnings</description>
        </channel></rss>"""
    )
    assert "No active weather warnings" in result
    assert "https://www.met.ie/warnings" in result


def _warning_channel(content: str) -> str:
    return f"<rss><channel><title>Met Éireann Warnings</title>{content}</channel></rss>"


@pytest.mark.parametrize(
    ("response", "status"),
    [
        ("<html><body>Maintenance</body></html>", 200),
        ("<weatherdata><product/></weatherdata>", 200),
        ("<rss/>", 200),
        ("<rss><channel/></rss>", 200),
        (_warning_channel("<items><item/></items>"), 200),
        (_warning_channel("<error>Offline</error>"), 200),
        (_warning_channel("<entry>Orange</entry>"), 200),
        (_warning_channel("<title>News</title>"), 200),
        (_warning_channel("Offline"), 200),
        (_warning_channel("<description><entry>Orange</entry></description>"), 200),
        ("<rss><channel><title>Weather Warnings Unavailable</title></channel></rss>", 200),
        ("<rss><channel><title>News</title></channel></rss>", 200),
        ("<rss><channel/><channel/></rss>", 200),
        ("<rss><channel/><item><title>Orange</title></item></rss>", 200),
        ("<rss><channel>", 200),
        ("Service error", 503),
    ],
)
def test_weather_warnings_unavailable(response: str, status: int):
    result = _warnings_from_rss(response, status)
    assert "warnings are currently unavailable" in result.lower()
    assert "No active" not in result
    assert "https://www.met.ie/warnings" in result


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
