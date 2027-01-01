# Azure Platform Engineering Toolkit

An open-source, modular toolkit for Azure platform engineering teams. The project
standardizes engineering workflows across infrastructure automation, Azure DevOps,
governance, cloud operations, golden paths and future agentic automation.

> **Status:** Phases 1 and 2 are complete. Phase 3 is adding configurable
> organization/community template directories to the Golden Path catalog.
> Azure SDK integrations and additional resource components are planned.

## Table of contents

- [Features](#implemented-capabilities)
  - [CLI and configuration](#configuration)
  - [Python API Golden Path and CI](#python-api-golden-path-and-ci)
  - [Custom template catalog](#custom-template-authoring)
  - [Azure Container Apps deployment](#azure-container-apps-deployment)
  - [Azure VM provisioning and scaffolding](#azure-vm-provisioning-and-scaffolding)
  - [GitHub Bicep and Terraform repositories](#github-infrastructure-repository-scaffolding)
- [Quick start](#quick-start)
- [Development and testing](#development)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [Security](#security)

## Implemented capabilities

- **CLI and configuration:** installable Python package with the `azeng` CLI,
  core commands, TOML configuration, environment overrides, and secret-safe
  configuration output.
- **Python API Golden Path:** environment-based settings, health/readiness
  endpoints, structured application JSON logs, consistent errors, tests, Docker
  support, and generated CI for GitHub Actions (default) or Azure DevOps.
- **Azure Container Apps:** optional deployment path using Bicep and Azure
  Verified Modules.
- **Azure VM:** infrastructure scaffolding and preview-first provisioning.
- **GitHub infrastructure repositories:** Bicep and Terraform starter repos
  created with `azeng rs bicep` and `azeng rs terraform`.
- **Custom templates:** manifest-based templates can be discovered and
  generated alongside built-in Golden Paths.
- **Quality checks:** structured logging, local prerequisite checks, unit and
  integration tests, linting, and pull-request CI.

The Python API deployment scaffold supports configurable workload purpose,
environment-specific parameter files, environment-aware Azure names and tags,
Log Analytics, and Application Insights telemetry.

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

### GitHub infrastructure repository scaffolding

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

### Azure VM provisioning and scaffolding

`azeng create vm` provisions a VM directly; you do not need to scaffold a
project or choose an infrastructure tool. It uses Azure CLI authentication,
previews the changes, and asks before deploying. VM defaults can be changed
with flags such as `--location`, `--size`, `--resource-group`, and
`--environment`. A public IP is opt-in and requires a restricted
`--ssh-source-cidr`. Use `azeng infra scaffold vm` only when you want editable
infrastructure code without deploying. Azure CLI is required only for
deployment.

### Azure Container Apps deployment

The Python API Golden Path includes an optional Container Apps deployment
path. It uses Bicep and pinned Azure Verified Modules, builds to Azure
Container Registry, uses managed identity for image pulls, and configures
Azure Monitor diagnostics and Application Insights telemetry. Deployments
preview changes with `what-if` and require confirmation. See
[Getting Started](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/docs/getting-started.md)
for the deployment workflow.

### Custom template authoring

Create a starter template and authoring guide in a catalog directory:

```bash
azeng golden-path init-template --name internal-service --output ./team-templates
```

The command creates:

```text
team-templates/
├── TEMPLATE_GUIDE.md
├── internal-service--manifest.toml
└── internal-service--README.md.tmpl
```

Edit the generated files and follow `TEMPLATE_GUIDE.md` to add project files,
variables, validation patterns, conditional files, or repeated files. The
command refuses to overwrite existing template files.

Try the template directly from the catalog directory:

```bash
azeng golden-path list --template-dir ./team-templates
azeng golden-path validate internal-service --template-dir ./team-templates --no-prompt
azeng golden-path generate internal-service --name orders --output ./generated \
  --template-dir ./team-templates
```

`validate` checks the manifest, variable values, output paths, and rendered
placeholders without writing a generated project. Pass `--var KEY=VALUE` for
required template variables without defaults.

Or register the catalog directory in `~/.config/azeng/config.toml`:

```toml
[golden_paths]
template_dirs = ["/path/to/team-templates"]
```

Then list and generate without repeating `--template-dir`:

```bash
azeng golden-path list
azeng golden-path generate internal-service --name orders --output ./generated
```

This creates `./generated/orders/README.md` with the project name rendered into
it. `AZENG_GOLDEN_PATHS_TEMPLATE_DIRS` can also specify multiple directories
separated by the platform path separator. Invalid manifests and duplicate
template names are rejected.

### Python API Golden Path and CI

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

See [the requirements](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/docs/requirements.md),
[architecture](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/docs/architecture.md),
[roadmap](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/docs/roadmap.md),
[getting started](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/docs/getting-started.md),
and [changelog](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/CHANGELOG.md)
for project context.

## Roadmap

1. Foundation and CLI — implemented
2. Golden Path Generator — Python API, provider-selectable CI, and initial Azure deployment paths
3. Extensible template catalog — in progress
4. Azure DevOps Toolkit
5. Infrastructure Automation
6. Security and Governance
7. Cloud Operations
8. Agentic AI
9. Ecosystem integrations

## Contributing

Contributions are welcome. Please read
[CONTRIBUTING.md](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/CONTRIBUTING.md)
and follow the repository's issue and pull request templates.

## Security

Report suspected vulnerabilities according to
[SECURITY.md](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/blob/main/SECURITY.md).
