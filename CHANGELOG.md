# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [0.7.0](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.6.0...v0.7.0) (2027-01-01)


### Features

* add template validation command to golden path CLI and update d… ([5d897af](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/5d897afd6ac31911ca307d2c33fbaec18c9dafee561124bb6617f66d3356d881))
* add template validation command to golden path CLI and update documentation ([3e49c87](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/3e49c8712855f459a5f53a28213857e5e1ae5836c71531975770d5f488a7d3f0))

## [0.6.0](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.5.0...v0.6.0) (2026-12-31)


### Features

* enhance verification workflow with Terraform setup and expanded checks ([417a57c](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/417a57cf645eaf2130e1e41389d661da2727a80f44aa3047c9f7091b99d37d9d))


### Bug Fixes

* specify repository in gh command for tag resolution in verification workflow ([859d8bd](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/859d8bdec407777ec01a943b0197ee5e467a5243cd1e190644c234b727111e7a))

## [0.5.0](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.4.0...v0.5.0) (2026-12-31)


### Features

* add verification step for published package in release workflow ([d427932](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/d42793203bedee34ba3c9ac043befbb8260b9f84a7c92e30a890ec398a3173ea))
* implement verification workflow for published packages and update contributing guidelines ([00ee7f5](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/00ee7f57a59479c79652808eb6b655704cf0fa89f86aa891a274e30a7350d7c7))

## [0.4.0](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.3.1...v0.4.0) (2026-12-31)


### Features

* implement extensible template catalog with custom template authoring and discovery ([9ccfbcf](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/9ccfbcfd4be767f208b030375fb06180ae41a1fde41150260234a0ed69d0a57e))

## [0.3.1](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.3.0...v0.3.1) (2026-12-29)


### Bug Fixes

* update release workflow to trigger on push to main branch ([a0077e9](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/a0077e9594ddb87db11c88832d2ca5a26cc535a7afe63fc1c61ab0e0edc4462f))
* update release workflow to trigger on push to main branch ([ba15527](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/ba155271607c27b57864fffeaf503a8437f39c975b4eb68cbc5dc3ee1b4085e3))

## [0.3.0](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/compare/v0.2.0...v0.3.0) (2026-12-29)


### Features

* add repository scaffolding commands for Bicep and Terraform ([1036a13](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/1036a132c6800e97248912eba1f38be61a284b20b40dc890d97c616478a4c25e))
* add repository scaffolding commands for Bicep and Terraform ([233ecb5](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/233ecb5d8bd4d16baa1f9b22001f387d3e5bf53fa4b795b480893ee0d595b045))


### Bug Fixes

* replace unstyle with custom _plain_output function for cleaner test assertions ([9a6e67f](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/9a6e67f17236a0c7caf6bdaf8275d676672d2a35b811ebd02554a593c8c705d9))
* unstyle output in repository scaffold tests for cleaner assertions ([0510921](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/0510921b8ae882feef753f810d3c279d610293fa2ce1f99ba1b7fedbc7901652))
* update release-please configuration and add versioning comment i… ([cd31890](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/cd3189043ecf10d64bcef16e6dcd0e1d3703559343c88514d427b04b174444b2))
* update release-please configuration and add versioning comment in __init__.py ([69dbf7c](https://github.com/build-with-shivam/azure-platform-engineering-toolkit/commit/69dbf7c65e01ed5d98eb821b6d938310542f4ad16f3a644b01b52a55801829bb))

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
