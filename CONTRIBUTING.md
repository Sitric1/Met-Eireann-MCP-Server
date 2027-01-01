# Contributing

Thanks for helping out! Bug reports, docs fixes and code are all welcome, and
you don't need to be an expert in MCP or weather data.

## Find something to do

- New here? Please read through the README.md and explore the project to get an
  understanding of the repo. Then try a
  [good first issue](https://github.com/Sitric1/Met-Eireann-MCP-Server/labels/good%20first%20issue).
- Comment on an issue before you start, so two people don't do the same work.
- Small fixes can go straight to a pull request. For a new feature or a larger
  change, open an issue first so we can agree on the approach.

## Set up

You need Python 3.11 or newer. Fork the repo on GitHub, then:

```bash
git clone https://github.com/YOUR-USERNAME/Met-Eireann-MCP-Server.git
cd Met-Eireann-MCP-Server
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pre-commit install
```

## Make your change

1. Create a branch: `git switch -c short-description`
2. Make the change, and add a test if behaviour changes.
3. Run every check with one command:

   ```bash
   pre-commit run --all-files
   ```

4. If users would notice the change, add a line under Unreleased in
   `CHANGELOG.md`.
5. Push your branch and open a pull request. The pr template is provided.

The tests work offline. `pytest -m integration` runs a few more against the live
Met Éireann API, and you only need it if you change `src/clients/`.

`AGENTS.md` explains where code goes and the project's few firm rules. It is
written for AI coding tools, but it is a quick read for people too.

## Using AI tools

AI-assisted contributions are welcome. Say which tool you used, and read and
understand the result before you open the pull request.

## After you open a pull request

The same checks run on GitHub. If it's your first contribution, a maintainer has
to start them, so don't worry if they sit waiting. Reviews can take a few days.

Your commits are squashed into one when the PR is merged.

## Security

Please report security problems privately. See [SECURITY.md](SECURITY.md).

## Conduct

Be respectful and constructive. Short or abrupt comments can come across as rude
even when they aren't meant that way, so please phrase feedback kindly. We want
this to be a welcoming place.
