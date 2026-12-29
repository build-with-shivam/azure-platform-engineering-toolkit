# Azure Platform Engineering Toolkit

An open-source, modular toolkit for Azure platform engineering teams. The project
standardizes engineering workflows across infrastructure automation, Azure DevOps,
governance, cloud operations, golden paths and future agentic automation.

> **Status:** Phase 1 is complete. Phase 2 includes the Python API Golden Path
> and an initial VM infrastructure path. Azure SDK integrations and additional
> resource components are planned, not yet implemented.

## Implemented capabilities

- Installable Python package with the `azeng` CLI.
- `azeng version`, `azeng info`, `azeng config show` and `azeng doctor`.
- TOML configuration with environment overrides and secret-safe output.
- Python API Golden Path with environment-based settings, health/readiness
  endpoints, structured application JSON logs, consistent errors, tests, Docker
  support, generated CI for GitHub Actions (default) or Azure DevOps, and an
  Azure Container Apps deployment path using Bicep and Azure Verified Modules.
  The deployment scaffold supports configurable workload purpose,
  environment-specific parameter files, environment-aware Azure names and tags,
  Log Analytics, and Application Insights telemetry.
- Plug-and-play VM provisioning with `azeng create vm`, using the active Azure
  CLI login. Users can optionally scaffold editable infrastructure code
  separately. VM deployments preview changes before confirmation and default
  to private networking without a public IP.
- GitHub infrastructure repository creation with `azeng rs bicep` or
  `azeng rs terraform`. These commands generate a versioned
  infrastructure Golden Path, initialize and push a Git repository, and apply
  trunk-based protection to `main` when supported by the GitHub plan.
- Structured logging and expected error handling.
- Local prerequisite checks that do not require Azure credentials.
- Unit and integration tests, linting and pull-request CI.


## Quick start

```bash
azeng --help
azeng version
azeng info
azeng config show
azeng doctor
azeng golden-path list
azeng golden-path generate python-api --name orders-api --output ./generated
azeng infra scaffold vm --name build-agent --output ./generated --no-prompt
gh auth login
azeng rs bicep --name platform-infra --owner my-org --visibility private
```

`azeng rs terraform` creates the Terraform starter. The long-form commands are
`azeng repo scaffold bicep` and `azeng repo scaffold terraform`. Repository
creation uses the GitHub CLI's existing login; `azeng` never asks for or stores
a PAT. Choose an owner and visibility interactively, or pass them as options.
A local checkout is created under the selected output directory, pushed to
GitHub, and configured to require pull requests, linear history, and resolved
conversations on `main`. GitHub plan/permission limits can prevent branch
protection (GitHub Free supports branch protection on public repositories;
private repositories require a supported paid plan). In that case the command
reports that the repository was created but protection still needs to be
configured.

`azeng create vm` provisions a VM directly; you do not need to scaffold a
project or choose an infrastructure tool. It uses Azure CLI authentication,
previews the changes, and asks before deploying. VM defaults can be changed
with flags such as `--location`, `--size`, `--resource-group`, and
`--environment`. A public IP is opt-in and requires a restricted
`--ssh-source-cidr`. Use `azeng infra scaffold vm` only when you want editable
infrastructure code without deploying. Azure CLI is required only for
deployment.

Choose the generated Python API CI provider and agent with template variables.
GitHub Actions defaults to `ubuntu-latest`; Azure DevOps can use a hosted image
or a self-hosted agent pool:

```bash
azeng golden-path generate python-api --name orders-api --output ./generated \
  --var ci_provider=azure-devops --var ci_agent=ubuntu-latest
```

Both generated pipelines run lint, formatting, tests, container build, and
Bicep validation. They do not publish images or deploy Azure resources.

## Configuration

Configuration defaults are defined in code. The toolkit optionally loads
`~/.config/azeng/config.toml`. Override the logging level with `AZENG_LOG_LEVEL`.
All environment variables prefixed with `AZENG_` can be converted to nested keys
using dots, for example `AZENG_LOGGING_LEVEL=DEBUG`.

Example:

```toml
[logging]
level = "DEBUG"

[doctor]
required_python = "3.11"
```

Use `azeng config show --config /path/to/config.toml` to inspect a specific file.
`config show` redacts values associated with secret, token, password, credential
and key names.

## Development

```bash
pytest
ruff check .
ruff format --check .
```

See [the requirements](docs/requirements.md),
[architecture](docs/architecture.md),
[roadmap](docs/roadmap.md),
[getting started](docs/getting-started.md),
and [changelog](CHANGELOG.md)
for project context.

## Roadmap

1. Foundation and CLI — implemented
2. Golden Path Generator — Python API, provider-selectable CI, and initial Azure deployment paths
3. Azure DevOps Toolkit
4. Infrastructure Automation
5. Security and Governance
6. Cloud Operations
7. Agentic AI
8. Ecosystem integrations

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md)
and follow the repository's issue and pull request templates.

## Security

Report suspected vulnerabilities according to [SECURITY.md](SECURITY.md).
