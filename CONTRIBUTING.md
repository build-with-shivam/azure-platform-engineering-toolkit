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

Create a short-lived branch from `main` and open a pull request targeting `main`.
Do not push feature work directly to `main`.

CI runs when the pull request is opened, reopened, edited, or updated, and
checks the GitHub-generated merge commit against the current `main`. It also
runs after changes land on `main`. A pull request must pass all CI checks
before merging: the `test` matrix for Python 3.11, 3.12, and 3.13, plus
`generated-project`.

Describe the problem, implementation, and validation in the pull request.
Include screenshots or command output only when useful.

### Protecting `main`

Repository administrators should configure a branch ruleset or branch
protection rule for `main` in GitHub settings:

- Require a pull request before merging.
- Require the CI checks listed above to pass.
- Require review from Code Owners if owner approval should be mandatory.
- Block force pushes and branch deletion.
- Do not allow routine direct-push bypasses.

Set review approval requirements according to the team's policy. These settings
must be enabled in GitHub; workflow YAML alone cannot enforce them.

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
changelog changes after a releasable change reaches `main`. That release pull
request also runs CI. Merging it creates a GitHub release, then the release
workflow builds and publishes the distributions to PyPI through Trusted
Publishing. The release job only runs for `main`, including when manually
dispatched. The separate **Verify Published Package** workflow runs after the
`Release` workflow completes successfully. It verifies the latest release by
default, waiting for the exact version to become installable from PyPI before
running the tagged test suite against that installed package. It also
generates every packaged Golden Path, checks both Python API CI variants, runs
the generated API tests and lint, builds its Docker image, and validates
generated Bicep and Terraform without deploying resources. Results appear in
the Actions run summary as a PASS/FAIL/SKIP table. Azure deployment and remote
GitHub repository creation are deliberately skipped to avoid credentials,
cloud costs, and external side effects. VM deployment and GitHub repository
creation command behavior is covered by mocked tests; the Container Apps
deploy script is syntax-checked without running Azure commands. A separate
microservice Golden Path is not yet available.
The workflow can also be run manually from the Actions tab, with an optional
release tag (blank uses the latest release).
Verification commands live in
[`scripts/verify-published-package.sh`](./scripts/verify-published-package.sh),
so add or update command steps there rather than embedding them in workflow
YAML. The test cases themselves live in `tests/` and are run from the release
tag. To run it locally, use `bash scripts/verify-published-package.sh vX.Y.Z`
from a repository checkout; optionally pass a second directory containing the
release-tagged source tests. Docker image building is skipped locally if
Docker or its daemon is unavailable; Bicep and Terraform checks are skipped if
their CLIs are unavailable. Configure a PyPI trusted publisher for
`build-with-shivam/azure-platform-engineering-toolkit`, workflow `release.yml`,
and GitHub environment `pypi`; create that environment in the repository
settings. Also enable **Allow GitHub Actions to create and approve pull
requests** under repository **Settings → Actions → General** so the workflow
can open the release pull request. No PyPI API token is needed.
