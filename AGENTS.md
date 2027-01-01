# Met Éireann MCP Server

An MCP server that gives AI assistants Irish weather data from Met Éireann.
It is a server only, not a Python library (ADR 0001).

## Check your work

```bash
pip install -e ".[dev]"
pre-commit run --all-files   # ruff, mypy and the offline tests
pytest -m integration        # calls the live API; run it after changing src/clients/
```

Done means every pre-commit hook passes, changed behaviour has a test, and
changes users would notice have a line under Unreleased in `CHANGELOG.md`.

## Where code goes

- `src/config.py`: settings from the CLI and environment, validated at startup
- `src/clients/met_eireann.py`: every HTTP request, including retries and spacing
- `src/services/forecast_service.py`: parsing, caching, rate limits, text output
- `src/tools/weather_tools.py`: MCP Tool definitions, kept thin

## Rules the code can't tell you

- **Keep the warnings line on every successful forecast.** Met Éireann's data
  licence requires it (ADR 0003).
- **Return readable text from every MCP Tool, including for failures.** An
  upstream error becomes a sentence the user can act on.
- **Call `service.check_rate_limit()` first in every MCP Tool,** so each call
  counts towards the client's limit.
- **Log with `logging`, which writes to stderr.** In stdio mode, stdout carries
  the MCP protocol, so a stray `print()` corrupts it.
- **Mock upstream HTTP in tests** (`respx` or a mocked client). Only tests marked
  `integration` use the network.
- **Stay on MCP SDK 1.x.** Version 2 needs its own migration.

## Before you change...

- names in code, docs or issues: use the terms in `GLOSSARY.md`
- architecture, Transport or licence behaviour: read `docs/adr/`, and say so in
  the PR if you disagree with a decision there
- GitHub issues or labels: read `docs/agents/issue-tracker.md` and
  `docs/agents/triage-labels.md`
- domain docs: read `docs/agents/domain.md`
