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

## Releases

Releases are managed by Release Please from Conventional Commit messages on
`main`. Use these prefixes in commit messages or squash-merge pull request titles:

- `feat:` proposes a minor version bump.
- `fix:` proposes a patch version bump.
- `feat!:` or another `!`-marked change proposes a breaking release. Before
  version `1.0.0`, breaking changes bump the minor version; from `1.0.0` onward,
  they bump the major version.
- `docs:`, `test:`, `chore:` and `ci:` changes do not trigger a release by
  themselves.

Release Please opens or updates a release pull request with the version and
changelog changes. Merging it creates a GitHub release and publishes the
distributions to PyPI through Trusted Publishing. Configure a PyPI trusted
publisher for `build-with-shivam/azure-platform-engineering-toolkit`, workflow
`release.yml`, and GitHub environment `pypi`; create that environment in the
repository settings. Also enable **Allow GitHub Actions to create and approve
pull requests** under repository **Settings → Actions → General** so the
workflow can open the release pull request. No PyPI API token is needed.
