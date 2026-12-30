"""Subprocess fixture: real MCP server, with upstream HTTP and clock boundaries stubbed."""

import os
from pathlib import Path
from types import SimpleNamespace

import httpx
import respx

from src.services import forecast_service

clock = Path(os.environ["TEST_CLOCK"])
requests = Path(os.environ["TEST_REQUESTS"])
forecast_service.time = SimpleNamespace(monotonic=lambda: float(clock.read_text()))


def upstream(request: httpx.Request) -> httpx.Response:
    with requests.open("a") as log:
        log.write(str(request.url) + "\n")
    if "rss.xml" in str(request.url):
        return httpx.Response(200, text="<rss><channel/></rss>")
    return httpx.Response(
        200,
        text='<weatherdata><product class="pointData">'
        '<time from="2026-04-26T12:00:00Z" to="2026-04-26T12:00:00Z">'
        '<location><temperature value="14.2"/></location></time></product></weatherdata>',
    )


if __name__ == "__main__":
    with respx.mock(assert_all_called=False) as router:
        router.get(host="openaccess.pf.api.met.ie").mock(side_effect=upstream)
        router.get(host="www.met.ie").mock(side_effect=upstream)
        from main import main

        main()
