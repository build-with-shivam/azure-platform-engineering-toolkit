# Azure Platform Engineering Toolkit

An open-source, modular toolkit for Azure platform engineering teams. The project
standardizes engineering workflows across infrastructure automation, Azure DevOps,
governance, cloud operations, golden paths and future agentic automation.

> **Status:** Phase 1 is complete and Phase 2 is in progress with an initial
> Python API Golden Path. Azure SDK functionality and the remaining modules are
> planned, not yet implemented.

## Implemented capabilities

- Installable Python package with the `azeng` CLI.
- `azeng version`, `azeng info`, `azeng config show` and `azeng doctor`.
- TOML configuration with environment overrides and secret-safe output.
- Python API Golden Path with environment-based settings, health/readiness
  endpoints, structured application JSON logs, consistent errors, tests, Docker
  support and generated GitHub Actions CI.
- Structured logging and expected error handling.
- Local prerequisite checks that do not require Azure credentials.
- Unit and integration tests, linting and pull-request CI.

## Installation

Requires Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Quick start

```bash
azeng --help
azeng version
azeng info
azeng config show
azeng doctor
azeng golden-path list
azeng golden-path generate python-api --name orders-api --output ./generated
```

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
2. Golden Path Generator — Python API template and generated-project CI in progress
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
