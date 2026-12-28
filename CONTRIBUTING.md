# Contributing

Thanks for your interest in improving the Met Éireann MCP Server.

## Getting started

1. Fork the repository and create a feature branch.
2. Install dependencies:

```bash
pip install -e ".[dev]"
```

3. Run tests before opening a PR:

```bash
pytest -m "not integration"
```

4. Install pre-commit hooks (ruff, mypy, pytest run automatically on commit):

```bash
pip install pre-commit
pre-commit install
```

## Development guidelines

- Python 3.11+, type annotations throughout.
- HTTP calls belong in `src/clients/met_eireann.py` only — no inline fetches elsewhere.
- Business logic and formatting belong in `src/services/forecast_service.py`.
- MCP tool definitions belong in `src/tools/weather_tools.py`.
- Add user-friendly tool output (plain readable text), not raw XML or dicts.
- Validate tool inputs before calling the service layer (e.g. valid city name check).
- Add or update tests in `tests/` when behaviour changes.

## Pull requests

When opening a pull request:

- Explain what changed and why.
- Include test evidence (`pytest` output summary).
- Keep changes focused and reviewable.
- Update `README.md` and `CHANGELOG.md` if behaviour or tooling changes.

## Issues

For bug reports, include:

- Steps to reproduce
- Expected behaviour
- Actual behaviour
- Environment details (Python version, OS, MCP client)

## Code of conduct

Be respectful and constructive in issues and pull requests.
