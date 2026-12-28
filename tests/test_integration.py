"""Integration smoke test against the live Met Éireann API.

Skipped by default. Run with:
    pytest -m integration
"""

import pytest

pytestmark = pytest.mark.integration


def test_api_status_live():
    from src.services.forecast_service import ForecastService

    svc = ForecastService()
    result = svc.health_check()
    assert result["status"] == "ok", f"API health check failed: {result}"


def test_dublin_forecast_live():
    from src.services.forecast_service import ForecastService

    svc = ForecastService()
    result = svc.get_dublin_forecast()
    assert isinstance(result, str)
    assert "met.ie/warnings" in result.lower()
    assert "Temp:" in result


def test_weather_alerts_live():
    from src.services.forecast_service import ForecastService

    svc = ForecastService()
    result = svc.get_weather_alerts()
    assert isinstance(result, str)
    assert "met.ie/warnings" in result.lower()
