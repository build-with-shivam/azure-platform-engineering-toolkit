# Getting Started

## Prerequisites

- Python 3.11 or newer
- Git for development
- Optional for VM deployments: Azure CLI and an active `az login` session
- Optional for Python API development: Docker

## Install for development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Run commands

```bash
azeng --help
azeng version
azeng info
azeng config show
azeng doctor
```

## Generate a Golden Path project

List available templates and create a Python API starter:

```bash
azeng golden-path list
azeng golden-path generate python-api --name orders-api --output ./generated \
  --var "description=Orders API service" \
  --var "purpose=Order processing API" \
  --var "environments=dev,test,prod" \
  --no-prompt
cd ./generated/orders-api
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn orders_api.main:app --reload
```

The generated service includes liveness (`/health`) and readiness (`/ready`)
endpoints, environment-based settings, structured JSON request/error logs,
consistent HTTP errors, pytest tests, Ruff tooling, and a Dockerfile. Generated
CI defaults to GitHub Actions; select Azure DevOps and configure the agent with
`--var ci_provider=azure-devops --var ci_agent=ubuntu-latest`. Both pipelines
run linting, formatting, tests, a container build, and Bicep validation. They do
not publish images or deploy Azure resources. For Azure Repos pull request
validation, configure a build validation branch policy. The optional Azure
Container Apps path provisions Azure Monitor
diagnostics, a Log Analytics workspace and workspace-based Application Insights.
The API exports OpenTelemetry data using a user-assigned managed identity. The
generator creates a new
`<output>/<name>` directory and refuses to overwrite an existing destination.
Templates are discovered from versioned TOML manifests. Use repeatable
`--var KEY=VALUE` options for manifest-declared custom values; unsupported
variables and values outside the declared constraints are rejected.
Interactive generation asks for customizable values when run in a terminal.
For the Python API, `purpose` is used as an Azure resource tag, and
`environments` is a comma-separated list that generates environment-specific
Bicep parameter files. If omitted, the generated deployment defaults to `dev`.

### Use team-owned templates

Scaffold an authoring starter in a template catalog directory:

```bash
azeng golden-path init-template --name internal-service --output ./team-templates
```

The command creates a versioned manifest, a sample README template, and
`TEMPLATE_GUIDE.md`, which describes variables, placeholder syntax, file naming,
and optional manifest features. Edit those files and add project files using
the naming convention documented in the guide.

Try it locally:

```bash
azeng golden-path list --template-dir ./team-templates
azeng golden-path generate internal-service --name orders --output ./generated \
  --template-dir ./team-templates
```

For ongoing use, register the catalog in `~/.config/azeng/config.toml`:

```toml
[golden_paths]
template_dirs = ["/path/to/team-templates"]
```

The configured list can also be set with
`AZENG_GOLDEN_PATHS_TEMPLATE_DIRS`, using the platform path separator between
directories. Each directory contains `<template-name>--manifest.toml` and
files named `<template-name>--<output-path>.tmpl`. Manifests are validated with
the same schema as packaged templates; duplicate template names are rejected.
The scaffold command never overwrites existing template authoring files.

## Deploy or scaffold a VM

To provision a VM directly, sign in to Azure and run:

```bash
az login
azeng create vm --name build-agent
```

The command uses the active Azure CLI subscription and prompts for any
unspecified settings with sensible defaults. It previews the deployment and
asks for confirmation before creating resources. You do not need to scaffold a
project or choose an infrastructure tool. Use flags to override defaults, and
`--yes` to skip the final prompt in reviewed automation runs.

```bash
azeng create vm --name build-agent --location eastus --size Standard_B2s \
  --ssh-public-key-file ~/.ssh/id_ed25519.pub
```

Defaults are `eastus`, `Standard_B2s`, `dev`, `azureuser`, and resource group
`rg-<vm-name>`. No public IP is created by default; enabling one requires
`--public-ip --ssh-source-cidr <your-ip-or-cidr>` so SSH is not open to the
internet.
The default private VM also has no outbound internet route; attach it to an
approved network and configure NAT or firewall egress if the workload requires
outbound connectivity.

To get editable infrastructure code without deploying, use the separate
scaffolding command:

```bash
azeng infra scaffold vm --name build-agent --output ./generated --no-prompt
```

This code-only path currently generates a Bicep project, including environment
parameter files, documentation, and Bicep CI.

## Run validation

```bash
pytest
ruff check .
ruff format --check .
```

## Development workflow

Create a branch, keep changes focused, add tests for behavior changes and run the
full local validation commands before opening a pull request.
