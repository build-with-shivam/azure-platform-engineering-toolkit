# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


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
- Expanded the Python API starter with runtime settings, JSON request/error
  logging, readiness and consistent HTTP error responses, Ruff tooling,
  generated-project GitHub Actions CI and non-root container execution.
- Added versioned TOML manifests for Golden Path discovery and manifest-validated
  project customization with repeatable `--var KEY=VALUE` options.
