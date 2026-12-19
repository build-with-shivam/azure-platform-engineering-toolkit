# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [0.2.0] - 2026-12-19

### Added

- Enabled generated Python API projects to select GitHub Actions (default) or
  Azure DevOps CI and configure a hosted image or self-hosted agent.
- Added Azure Pipelines validation for linting, formatting, tests, container
  builds and Bicep validation.

## [0.1.2] - 2026-12-14

### Fixed

- Support Azure CLI `.cmd` and `.bat` launchers on Windows during subscription
  resolution and infrastructure deployment.

## [0.1.1] - 2026-12-12

### Added

- Expanded the Python API starter with runtime settings, JSON request/error
  logging, readiness and consistent HTTP error responses, Ruff tooling,
  generated-project GitHub Actions CI and non-root container execution.
- Added versioned TOML manifests for Golden Path discovery and manifest-validated
  project customization with repeatable `--var KEY=VALUE` options.
- Added an opt-in Azure Container Apps deployment path for the Python API using
  pinned AVM Bicep modules, ACR remote builds, a managed image-pull identity and
  explicit Azure CLI what-if/deploy confirmations.
- Added optional purpose and environment inputs, environment-aware Azure names
  and tags, per-environment Bicep parameter files, and interactive generation
  prompts with non-interactive defaults.
- Added Azure Monitor observability with Log Analytics diagnostics, workspace-
  based Application Insights, and OpenTelemetry export authenticated through
  the app's managed identity.
- Added a standalone VM infrastructure Golden Path with Bicep scaffolding,
  environment parameter files, pinned AVM, and generated Bicep CI.
- Added `azeng infra scaffold vm` for code-only generation and `azeng create vm`
  for Azure CLI authenticated what-if and confirmed provisioning. The VM uses
  SSH keys, Trusted Launch, managed identity, private networking by default,
  and restricted SSH when public IP access is explicitly enabled.

## [0.1.0] - 2026-12-11

### Added

- `azeng` Typer CLI entry point.
- `azeng version`, `azeng info`, `azeng config show` and `azeng doctor` commands.
- TOML configuration loading with `AZENG_*` environment overrides.
- Secret-safe effective configuration rendering.
- Structured logging and domain exception foundations.
- Modular source layout for all planned toolkit areas.
- Pytest unit and integration test coverage.
- Ruff linting and formatting configuration.
- GitHub Actions CI for pull requests and pushes.
- Requirements, architecture, roadmap and getting-started documentation.
- Open-source governance, security, issue and pull request documentation.
- `azeng golden-path list` to discover built-in project templates.
- `azeng golden-path generate python-api` to create a FastAPI service starter
  with a health endpoint, test, Dockerfile and instructions.
- Safe project-name validation and refusal to overwrite existing output directories.
