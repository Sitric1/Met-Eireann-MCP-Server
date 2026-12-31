"""Business logic: XML parsing, caching, and LLM-friendly formatting."""

import logging
import os
import threading
import time
from collections import defaultdict, deque
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from xml.etree import ElementTree as ET

from cachetools import TTLCache

from src.clients.met_eireann import MetEireannClient

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# City → (lat, lon) registry
# ---------------------------------------------------------------------------

IRISH_LOCATIONS: dict[str, tuple[float, float]] = {
    "dublin": (53.3498, -6.2603),
    "cork": (51.8985, -8.4756),
    "galway": (53.2707, -9.0568),
    "limerick": (52.6638, -8.6267),
    "waterford": (52.2593, -7.1101),
    "kilkenny": (52.6541, -7.2448),
    "sligo": (54.2697, -8.4694),
    "wexford": (52.3369, -6.4633),
    "drogheda": (53.7145, -6.3506),
    "dundalk": (54.0038, -6.4147),
    "tralee": (52.2675, -9.7032),
    "ennis": (52.8435, -8.9863),
    "athlone": (53.4225, -7.9403),
    "letterkenny": (54.9558, -7.7336),
    "mullingar": (53.5244, -7.3378),
    "belmullet": (54.2240, -9.9897),
    "malin head": (55.3667, -7.3333),
    "shannon": (52.7027, -8.9224),
    "rosslare": (52.2556, -6.3394),
    "valentia": (51.9372, -10.2753),
    "carlow": (52.8408, -6.9261),
    "cavan": (53.9908, -7.3601),
    "donegal": (54.6543, -8.1100),
    "kildare": (53.1578, -6.9109),
    "laois": (52.9943, -7.3318),
    "leitrim": (54.1235, -8.0016),
    "longford": (53.7276, -7.7992),
    "louth": (53.9255, -6.4819),
    "mayo": (53.8477, -9.2989),
    "meath": (53.6055, -6.6564),
    "monaghan": (54.2490, -6.9683),
    "offaly": (53.2730, -7.4941),
    "roscommon": (53.6254, -8.1890),
    "tipperary": (52.4735, -8.1619),
    "westmeath": (53.5247, -7.4630),
    "wicklow": (52.9808, -6.0440),
    "clare": (52.9045, -8.9808),
    "kerry": (52.1545, -9.5669),
}

# Default cache settings. TTL is longer in hosted (streamable-http) mode
# because Met Éireann updates forecasts roughly hourly.
_DEFAULT_CACHE_TTL_STDIO = 600
_DEFAULT_CACHE_TTL_HOSTED = 1800
_DEFAULT_CACHE_MAXSIZE = 256

# Ireland bounding box (including nearby waters covered by the API).
_IRELAND_BBOX = (51.4, 55.5, -10.6, -5.9)  # min_lat, max_lat, min_lon, max_lon

_WARNINGS_URL = "https://www.met.ie/warnings"
_WARNINGS_LINE = f"Active Met Éireann warnings: see {_WARNINGS_URL}\n"

_DEFAULT_RATE_LIMIT = 30  # calls per window per client
_DEFAULT_RATE_WINDOW = 60  # seconds


class RateLimiter:
    """Sliding-window per-client rate limiter. Thread-safe."""

    def __init__(self, max_calls: int, window_seconds: int) -> None:
        self._max_calls = max_calls
        self._window = window_seconds
        self._calls: dict[object, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, client_key: object) -> bool:
        """Return True if the call is allowed, False if rate-limited."""
        with self._lock:
            now = time.monotonic()
            # Sweep all inactive identities, including clients that never return.
            expired = [
                key
                for key, calls in self._calls.items()
                if not calls or now - calls[-1] >= self._window
            ]
            for key in expired:
                del self._calls[key]
            window = self._calls[client_key]
            while window and now - window[0] >= self._window:
                window.popleft()
            if len(window) >= self._max_calls:
                return False
            window.append(now)
            return True


# ---------------------------------------------------------------------------
# XML parsing
# ---------------------------------------------------------------------------


def _float_attr(el: ET.Element | None, attr: str, default: float | None = None) -> float | None:
    if el is None:
        return default
    raw = el.get(attr)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _parse_xml(root: ET.Element) -> list[dict[str, Any]]:
    """Parse locationforecast XML into a flat list of normalized dicts.

    Each dict has at minimum "from" and "to" ISO timestamps.
    Point-in-time entries (from==to) carry temperature/wind/humidity.
    Period entries (from!=to) carry precipitation and weather symbol.
    """
    forecasts: list[dict[str, Any]] = []
    product = root.find(".//product[@class='pointData']")
    if product is None:
        logger.warning("No pointforecast product found in XML")
        return forecasts

    for time_el in product.findall("time"):
        from_ts = time_el.get("from", "")
        to_ts = time_el.get("to", "")
        loc = time_el.find("location")
        if loc is None:
            continue

        entry: dict[str, Any] = {"from": from_ts, "to": to_ts, "is_period": from_ts != to_ts}

        temp = loc.find("temperature")
        if temp is not None:
            entry["temperature_c"] = _float_attr(temp, "value")

        wind_speed = loc.find("windSpeed")
        if wind_speed is not None:
            entry["wind_mps"] = _float_attr(wind_speed, "mps")
            entry["wind_beaufort"] = _float_attr(wind_speed, "beaufort")
            entry["wind_name"] = wind_speed.get("name", "")

        wind_dir = loc.find("windDirection")
        if wind_dir is not None:
            entry["wind_dir"] = wind_dir.get("name", "")
            entry["wind_deg"] = _float_attr(wind_dir, "deg")

        gust = loc.find("windGust")
        if gust is not None:
            entry["gust_mps"] = _float_attr(gust, "mps")

        humidity = loc.find("humidity")
        if humidity is not None:
            entry["humidity_pct"] = _float_attr(humidity, "value")

        pressure = loc.find("pressure")
        if pressure is not None:
            entry["pressure_hpa"] = _float_attr(pressure, "value")

        cloud = loc.find("cloudiness")
        if cloud is not None:
            entry["cloud_pct"] = _float_attr(cloud, "percent")

        dew = loc.find("dewpointTemperature")
        if dew is not None:
            entry["dewpoint_c"] = _float_attr(dew, "value")

        precip = loc.find("precipitation")
        if precip is not None:
            entry["precip_mm"] = _float_attr(precip, "value")

        symbol = loc.find("symbol")
        if symbol is not None:
            entry["symbol"] = symbol.get("id", "")

        forecasts.append(entry)

    return forecasts


def _mps_to_kmh(mps: float | None) -> str:
    if mps is None:
        return "n/a"
    return f"{mps * 3.6:.0f}"


def _fmt_time(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%a %d %b %H:%M UTC")
    except ValueError:
        return iso


def _fmt_period(start: str, end: str) -> str:
    try:
        first = datetime.fromisoformat(start)
        last = datetime.fromisoformat(end)
    except ValueError:
        return f"Period {_fmt_time(start)} to {_fmt_time(end)}"

    if first.date() == last.date():
        return f"Period {first:%a %d %b %H:%M}-{last:%H:%M} UTC"
    return f"Period {first:%a %d %b %H:%M} to {last:%a %d %b %H:%M} UTC"


def _format_forecasts(forecasts: list[dict[str, Any]], max_entries: int | None = None) -> str:
    """Produce LLM-friendly text from parsed forecast dicts.

    Limit distinct start times, never split the Forecast Periods at a given start.
    Sort by end time and text so overlapping periods are independent of XML order.
    """
    if not forecasts:
        return "No forecast data available."

    rows: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for entry in forecasts:
        start, end = entry["from"], entry["to"]
        if entry["is_period"]:
            label = _fmt_period(start, end)
            precip = entry.get("precip_mm")
            parts = [label, f"Precip: {precip} mm" if precip is not None else "Precip: n/a"]
            if entry.get("symbol"):
                parts.append(f"Symbol: {entry['symbol']}")
            rows[start].add((end, " | ".join(parts)))
            continue

        time_str = _fmt_time(entry["from"])
        parts = [time_str]

        temp = entry.get("temperature_c")
        parts.append(f"Temp: {temp:.1f}°C" if temp is not None else "Temp: n/a")

        humidity = entry.get("humidity_pct")
        if humidity is not None:
            parts.append(f"Humidity: {humidity:.0f}%")

        wind_mps = entry.get("wind_mps")
        wind_dir = entry.get("wind_dir", "")
        wind_name = entry.get("wind_name", "")
        parts.append(f"Wind: {_mps_to_kmh(wind_mps)} km/h {wind_dir} ({wind_name})")

        gust = entry.get("gust_mps")
        if gust is not None:
            parts.append(f"Gusts: {_mps_to_kmh(gust)} km/h")

        pressure = entry.get("pressure_hpa")
        if pressure is not None:
            parts.append(f"Pressure: {pressure:.0f} hPa")

        cloud = entry.get("cloud_pct")
        if cloud is not None:
            parts.append(f"Cloud: {cloud:.0f}%")

        rows[start].add((end, " | ".join(parts)))

    starts = sorted(rows)[:max_entries]
    return "\n".join(line for start in starts for _, line in sorted(rows[start]))


class _WarningText(HTMLParser):
    """Keep the text of inline elements and separate paragraphs and list items."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"p", "br", "div", "li"}:
            self.parts.append("\n")
        if tag == "li":
            self.parts.append("• ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div", "li"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _warning_text(field: ET.Element | None) -> str:
    if field is None:
        return ""
    # The RSS feed escapes HTML in descriptions. Preserve child elements too
    # when the XML contains inline tags instead of escaped text or CDATA.
    text = ET.tostring(field, encoding="unicode") if len(field) else field.text or ""
    parser = _WarningText()
    parser.feed(text)
    parser.close()
    lines = "".join(parser.parts).splitlines()
    return "\n  ".join(" ".join(line.split()) for line in lines if line.strip())


def _format_warnings(root: ET.Element) -> str:
    """Summarise the RSS channel without treating an unrecognised feed as empty."""
    if root.tag != "rss" or len(root) != 1 or root[0].tag != "channel":
        raise ValueError("Expected one RSS channel")

    channel = root[0]
    items = channel.findall("item")
    if items != root.findall(".//{*}item"):
        raise ValueError("Unexpected RSS item structure")
    channel_title = (channel.findtext("title") or "").strip()
    if channel_title and "warning" not in channel_title.casefold():
        raise ValueError("Expected the Weather Warnings channel")

    if not items:
        # Only known channel metadata is evidence of an empty feed. An error
        # element or a new format for warnings must never mean "no warnings".
        metadata = {
            "title",
            "link",
            "description",
            "copyright",
            "language",
            "pubDate",
            "lastBuildDate",
            "ttl",
            "generator",
            "{http://www.w3.org/2005/Atom}link",
        }
        # A title such as "Weather Warnings Unavailable" contains "warnings"
        # too. Require the provider's channel name before giving an all-clear.
        title = " ".join(channel_title.casefold().split()).replace("éireann", "eireann")
        if (
            title not in {"met eireann warnings", "met eireann weather warnings"}
            or len(channel.findall("title")) != 1
            or any((part or "").strip() for part in (root.text, channel.text, channel.tail))
            or any(
                field.tag not in metadata or len(field) or (field.tail or "").strip()
                for field in channel
            )
        ):
            raise ValueError("Unrecognised empty warnings channel")
        return f"No active weather warnings for Ireland.\nCheck {_WARNINGS_URL} for details."

    lines = [f"Active Met Éireann weather warnings ({len(items)}):"]
    for item in items:
        title = _warning_text(item.find("title")) or "Unknown warning"
        desc = _warning_text(item.find("description"))
        link = (item.findtext("link") or "").strip()
        entry = f"- {title}"
        if desc:
            entry += f": {desc}"
        if link:
            entry += f"\n  {link}"
        lines.append(entry)
    lines.append(f"\nFull details: {_WARNINGS_URL}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class ForecastService:
    """High-level forecast operations with per-instance caching."""

    def __init__(
        self,
        client: MetEireannClient | None = None,
        cache_ttl: int | None = None,
        cache_maxsize: int | None = None,
        rate_limit: int | None = None,
        rate_window: int | None = None,
    ) -> None:
        if cache_ttl is None:
            env_ttl = os.environ.get("CACHE_TTL_SECONDS")
            if env_ttl:
                cache_ttl = int(env_ttl)
            else:
                transport = os.environ.get("MCP_TRANSPORT", "stdio")
                cache_ttl = (
                    _DEFAULT_CACHE_TTL_HOSTED
                    if transport == "streamable-http"
                    else _DEFAULT_CACHE_TTL_STDIO
                )
        if cache_maxsize is None:
            env_max = os.environ.get("CACHE_MAX_ENTRIES")
            cache_maxsize = int(env_max) if env_max else _DEFAULT_CACHE_MAXSIZE

        self._cache: TTLCache = TTLCache(maxsize=cache_maxsize, ttl=cache_ttl)

        if rate_limit is None:
            rate_limit = int(os.environ.get("RATE_LIMIT_PER_CLIENT", str(_DEFAULT_RATE_LIMIT)))
        if rate_window is None:
            rate_window = int(
                os.environ.get("RATE_LIMIT_WINDOW_SECONDS", str(_DEFAULT_RATE_WINDOW))
            )
        self._rate_limiter = RateLimiter(max_calls=rate_limit, window_seconds=rate_window)
        self._client = client or MetEireannClient()

    def check_rate_limit(self, client_key: object = "default") -> str | None:
        """Return an error string if rate-limited, else None."""
        if not self._rate_limiter.allow(client_key):
            return "Rate limit exceeded. Please wait a moment before making more requests."
        return None

    def get_point_forecast(self, lat: float, lon: float) -> str:
        """Return LLM-friendly forecast for (lat, lon)."""
        min_lat, max_lat, min_lon, max_lon = _IRELAND_BBOX
        if not (min_lat <= lat <= max_lat and min_lon <= lon <= max_lon):
            return (
                f"Coordinates ({lat}, {lon}) are outside Ireland and nearby waters. "
                f"This server covers lat {min_lat}–{max_lat}, lon {min_lon}–{max_lon} only."
            )

        cache_key = (round(lat, 4), round(lon, 4))
        if cache_key in self._cache:
            logger.debug("Cache hit for %s", cache_key)
            return self._cache[cache_key]  # type: ignore[no-any-return]

        try:
            root = self._client.get_point_forecast(lat, lon)
            forecasts = _parse_xml(root)
            result = _WARNINGS_LINE + _format_forecasts(forecasts)
        except ValueError as exc:
            result = f"Invalid request: {exc}"
        except ConnectionError as exc:
            result = f"Met Éireann API is currently unreachable: {exc}"
        except Exception as exc:
            logger.exception("Unexpected forecast error for (%s, %s)", lat, lon)
            result = f"Unexpected error fetching forecast: {exc}"

        self._cache[cache_key] = result
        return result

    def get_dublin_forecast(self) -> str:
        lat, lon = IRISH_LOCATIONS["dublin"]
        return self.get_point_forecast(lat, lon)

    def get_city_forecast(self, city: str) -> str:
        """Return forecast for a named Irish city or county."""
        key = city.lower().strip()
        coords = IRISH_LOCATIONS.get(key)
        if coords is None:
            available = ", ".join(sorted(IRISH_LOCATIONS))
            return f"Unknown location '{city}'. Available locations: {available}"
        lat, lon = coords
        return self.get_point_forecast(lat, lon)

    def health_check(self) -> dict:
        return self._client.health_check()

    def get_weather_alerts(self) -> str:
        """Fetch active Met Éireann weather warnings from the official RSS feed."""
        try:
            return _format_warnings(self._client.get_warnings_rss())
        except Exception as exc:
            logger.warning("Weather Warnings feed unavailable: %s", exc)
            return (
                "Met Éireann weather warnings are currently unavailable.\n"
                f"Check {_WARNINGS_URL} for updates."
            )
