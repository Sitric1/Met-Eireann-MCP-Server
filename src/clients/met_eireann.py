"""HTTP client for the Met Éireann Open Access Forecast API."""

import logging
import threading
import time
from xml.etree import ElementTree as ET

import httpx

logger = logging.getLogger(__name__)

_BASE_URL = "http://openaccess.pf.api.met.ie/metno-wdb2ts/locationforecast"
_WARNINGS_RSS_URL = "https://www.met.ie/warningsxml/rss.xml"
_USER_AGENT = "MetEireannMCPServer/0.2.0 (+https://github.com/Sitric1/Met-Eireann-MCP-Server)"
_DEFAULT_TIMEOUT = 20.0
_DEFAULT_MAX_RETRIES = 3
_MIN_REQUEST_INTERVAL = 1.0  # rate limit: ≥1s between requests


class MetEireannClient:
    """Thin HTTP client wrapping the Met Éireann locationforecast endpoint.

    Handles retries with exponential backoff, rate limiting, and XML parsing.
    Thread-safe for concurrent MCP tool calls.
    """

    def __init__(
        self,
        timeout: float = _DEFAULT_TIMEOUT,
        max_retries: int = _DEFAULT_MAX_RETRIES,
    ) -> None:
        self._timeout = timeout
        self._max_retries = max_retries
        self._lock = threading.Lock()
        self._last_request_at: float = 0.0
        self._http = httpx.Client(
            headers={"User-Agent": _USER_AGENT},
            timeout=timeout,
            follow_redirects=True,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_point_forecast(self, lat: float, lon: float) -> ET.Element:
        """Fetch and parse the XML point forecast for (lat, lon).

        Raises:
            ValueError: coordinates out of range or XML unparseable.
            ConnectionError: API unreachable after all retries.
            httpx.HTTPStatusError: non-retryable 4xx from the server.
        """
        if not (-90 <= lat <= 90):
            raise ValueError(f"Latitude {lat} out of range [-90, 90].")
        if not (-180 <= lon <= 180):
            raise ValueError(f"Longitude {lon} out of range [-180, 180].")

        return self._fetch_xml(_BASE_URL, params={"lat": lat, "long": lon})

    def get_warnings_rss(self) -> ET.Element:
        """Fetch and parse the Met Éireann weather warnings RSS feed.

        Raises:
            ValueError: XML unparseable.
            ConnectionError: feed unreachable after all retries.
            httpx.HTTPStatusError: non-retryable 4xx from the server.
        """
        return self._fetch_xml(_WARNINGS_RSS_URL)

    def health_check(self) -> dict:
        """Probe the API with Dublin coordinates. Returns status dict."""
        try:
            self.get_point_forecast(53.3498, -6.2603)
            return {"status": "ok", "endpoint": _BASE_URL}
        except Exception as exc:
            return {"status": "error", "endpoint": _BASE_URL, "detail": str(exc)}

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _fetch_xml(self, url: str, params: dict | None = None) -> ET.Element:
        """GET url with retries, rate limiting, and XML parsing."""
        last_error: Exception | None = None

        for attempt in range(self._max_retries):
            self._rate_limit()
            try:
                logger.debug("GET %s params=%s attempt=%d", url, params, attempt + 1)
                response = self._http.get(url, params=params)
                response.raise_for_status()
                try:
                    return ET.fromstring(response.text)
                except ET.ParseError as exc:
                    raise ValueError(f"XML parse error: {exc}") from exc

            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning("Timeout on attempt %d for %s", attempt + 1, url)

            except httpx.HTTPStatusError as exc:
                if exc.response.status_code < 500:
                    raise
                last_error = exc
                logger.warning(
                    "HTTP %d on attempt %d for %s",
                    exc.response.status_code,
                    attempt + 1,
                    url,
                )

            if attempt < self._max_retries - 1:
                backoff = 2**attempt
                logger.info("Backoff %ds before retry %d", backoff, attempt + 2)
                time.sleep(backoff)

        raise ConnectionError(f"API unreachable after {self._max_retries} attempts: {last_error}")

    def _rate_limit(self) -> None:
        with self._lock:
            elapsed = time.monotonic() - self._last_request_at
            if elapsed < _MIN_REQUEST_INTERVAL:
                time.sleep(_MIN_REQUEST_INTERVAL - elapsed)
            self._last_request_at = time.monotonic()

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "MetEireannClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
