# Contributing

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

## Expectations

- Keep modules independent and CLI commands thin.
- Add or update tests for behavior changes.
- Do not add Azure credentials or environment-specific resource names.
- Prefer mocks/test doubles for Azure-dependent code.
- Keep public behavior documented.
- Use conventional commits, for example `feat: add doctor command`.

## Pull requests

Describe the problem, implementation and validation. Include screenshots or command
output only when useful. A pull request should pass the GitHub Actions workflow
before review.
