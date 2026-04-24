# Contributing

Thanks for your interest in improving the Met Eireann MCP Server.

## Getting started

1. Fork the repository and create a feature branch.
2. Install dependencies:

```bash
npm install
```

3. Run tests and build before opening a PR:

```bash
npm test
npm run build
```

## Development guidelines

- Use TypeScript strict mode conventions already used in `src/`.
- Keep GraphQL API calls in `src/api/graphql.ts` via the shared `query()` helper.
- Add user-friendly tool output (plain readable text), not raw JSON.
- Validate tool inputs before calling upstream APIs.
- Add or update tests in `tests/` when behavior changes.

## Pull requests

When opening a pull request:

- Explain what changed and why.
- Include test evidence (`npm test`, `npm run build` output summary).
- Keep changes focused and reviewable.
- Update `README.md` and `CHANGELOG.md` if behavior or tooling changes.

## Issues

For bug reports, include:

- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment details (Node version, OS, MCP client)

## Code of conduct

Be respectful and constructive in issues and pull requests.
