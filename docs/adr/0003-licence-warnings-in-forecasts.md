# Weather warnings must accompany forecast output

The Met Éireann Open Data Licence requires that weather warnings are displayed
alongside any forecast data. Every forecast response from this server therefore
prepends a one-line warnings pointer: active warning summary (or "none") plus the
URL https://www.met.ie/warnings. This is a legal requirement, not a feature.

Considered: omitting the warnings line and relying on the separate
`get_weather_alerts` tool. Rejected because the licence requires warnings to be
shown *alongside* forecasts, not merely available on request.
