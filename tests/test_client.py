"""Tests for MetEireannClient — connectivity, retries, error handling."""

from unittest.mock import patch
from xml.etree import ElementTree as ET

import httpx
import pytest
import respx

from src.clients.met_eireann import _BASE_URL, _WARNINGS_RSS_URL, MetEireannClient

_MINIMAL_XML = """<?xml version="1.0"?>
<weatherdata>
  <product class="pointforecast">
    <time datatype="forecast" from="2026-01-01T12:00:00Z" to="2026-01-01T12:00:00Z">
      <location altitude="10" latitude="53.35" longitude="-6.26">
        <temperature id="TTT" unit="celsius" value="12.5"/>
      </location>
    </time>
  </product>
</weatherdata>"""


@respx.mock
def test_get_point_forecast_success():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(200, text=_MINIMAL_XML))
    client = MetEireannClient()
    root = client.get_point_forecast(53.3498, -6.2603)
    assert isinstance(root, ET.Element)
    temp = root.find(".//temperature")
    assert temp is not None
    assert float(temp.get("value")) == 12.5


@respx.mock
def test_get_point_forecast_retries_on_500():
    responses = [
        httpx.Response(500),
        httpx.Response(500),
        httpx.Response(200, text=_MINIMAL_XML),
    ]
    respx.get(_BASE_URL).mock(side_effect=responses)
    client = MetEireannClient(max_retries=3)
    with patch("time.sleep"):
        root = client.get_point_forecast(53.3498, -6.2603)
    assert root is not None


@respx.mock
def test_get_point_forecast_raises_after_all_retries():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(500))
    client = MetEireannClient(max_retries=2)
    with patch("time.sleep"), pytest.raises(ConnectionError):
        client.get_point_forecast(53.3498, -6.2603)


@respx.mock
def test_get_point_forecast_does_not_retry_404():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(404))
    client = MetEireannClient(max_retries=3)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_point_forecast(53.3498, -6.2603)


def test_invalid_latitude_raises():
    client = MetEireannClient()
    with pytest.raises(ValueError, match="Latitude"):
        client.get_point_forecast(91.0, 0.0)


def test_invalid_longitude_raises():
    client = MetEireannClient()
    with pytest.raises(ValueError, match="Longitude"):
        client.get_point_forecast(0.0, 181.0)


@respx.mock
def test_bad_xml_raises_value_error():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(200, text="not xml at all<<<"))
    client = MetEireannClient()
    with pytest.raises(ValueError, match="XML parse error"):
        client.get_point_forecast(53.3498, -6.2603)


@respx.mock
def test_health_check_ok():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(200, text=_MINIMAL_XML))
    client = MetEireannClient()
    result = client.health_check()
    assert result["status"] == "ok"
    assert _BASE_URL in result["endpoint"]


@respx.mock
def test_health_check_error():
    respx.get(_BASE_URL).mock(return_value=httpx.Response(503))
    client = MetEireannClient(max_retries=1)
    with patch("time.sleep"):
        result = client.health_check()
    assert result["status"] == "error"
    assert "detail" in result


@respx.mock
def test_timeout_triggers_retry():
    responses = [
        httpx.TimeoutException("timed out"),
        httpx.Response(200, text=_MINIMAL_XML),
    ]
    respx.get(_BASE_URL).mock(side_effect=responses)
    client = MetEireannClient(max_retries=2)
    with patch("time.sleep"):
        root = client.get_point_forecast(53.3498, -6.2603)
    assert root is not None


# ---------------------------------------------------------------------------
# Warnings RSS
# ---------------------------------------------------------------------------

_RSS_XML = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Warnings</title>
<item><title>Yellow Warning: Wind</title></item>
</channel></rss>"""


@respx.mock
def test_get_warnings_rss_success():
    respx.get(_WARNINGS_RSS_URL).mock(return_value=httpx.Response(200, text=_RSS_XML))
    client = MetEireannClient()
    root = client.get_warnings_rss()
    assert isinstance(root, ET.Element)
    items = root.findall(".//item")
    assert len(items) == 1


@respx.mock
def test_get_warnings_rss_retries_on_500():
    responses = [
        httpx.Response(500),
        httpx.Response(200, text=_RSS_XML),
    ]
    respx.get(_WARNINGS_RSS_URL).mock(side_effect=responses)
    client = MetEireannClient(max_retries=2)
    with patch("time.sleep"):
        root = client.get_warnings_rss()
    assert root is not None


@respx.mock
def test_get_warnings_rss_raises_after_retries():
    respx.get(_WARNINGS_RSS_URL).mock(return_value=httpx.Response(503))
    client = MetEireannClient(max_retries=2)
    with patch("time.sleep"), pytest.raises(ConnectionError):
        client.get_warnings_rss()
