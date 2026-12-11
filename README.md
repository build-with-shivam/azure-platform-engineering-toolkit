# Azure Platform Engineering Toolkit

An open-source, modular toolkit for Azure platform engineering teams. The project
standardizes engineering workflows across infrastructure automation, Azure DevOps,
governance, cloud operations, golden paths and future agentic automation.

> **Status:** Phase 1 (Foundation and CLI Framework) is implemented. Azure SDK
> functionality and the later modules are planned, not yet implemented.

## Phase 1 capabilities

- Installable Python package with the `azeng` CLI.
- `azeng version`, `azeng info`, `azeng config show` and `azeng doctor`.
- TOML configuration with environment overrides and secret-safe output.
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

See [the requirements](/Users/shivam/Projects/azure-platform-engineering-toolkit/docs/requirements.md),
[architecture](/Users/shivam/Projects/azure-platform-engineering-toolkit/docs/architecture.md),
[roadmap](/Users/shivam/Projects/azure-platform-engineering-toolkit/docs/roadmap.md),
[getting started](/Users/shivam/Projects/azure-platform-engineering-toolkit/docs/getting-started.md),
and [changelog](/Users/shivam/Projects/azure-platform-engineering-toolkit/CHANGELOG.md)
for project context.

## Roadmap

1. Foundation and CLI
2. Golden Path Generator
3. Azure DevOps Toolkit
4. Infrastructure Automation
5. Security and Governance
6. Cloud Operations
7. Agentic AI
8. Ecosystem integrations

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](/Users/shivam/Projects/azure-platform-engineering-toolkit/CONTRIBUTING.md)
and follow the repository's issue and pull request templates.

## Security

Report suspected vulnerabilities according to [SECURITY.md](/Users/shivam/Projects/azure-platform-engineering-toolkit/SECURITY.md).
