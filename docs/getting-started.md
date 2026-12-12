# Getting Started

## Prerequisites

- Python 3.11 or newer
- Git for development
- Optional: Azure CLI, Terraform and Docker for relevant future workflows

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
  --var "description=Orders API service"
cd ./generated/orders-api
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn orders_api.main:app --reload
```

The generated service includes liveness (`/health`) and readiness (`/ready`)
endpoints, environment-based settings, structured JSON request/error logs,
consistent HTTP errors, pytest tests, Ruff tooling, a Dockerfile and a GitHub
Actions workflow. The generated CI runs linting, formatting, tests and a
container build without Azure credentials. The generator creates a new
`<output>/<name>` directory and refuses to overwrite an existing destination.
Templates are discovered from versioned TOML manifests. Use repeatable
`--var KEY=VALUE` options for manifest-declared custom values; unsupported
variables and values outside the declared constraints are rejected.

## Run validation

```bash
pytest
ruff check .
ruff format --check .
```

## Development workflow

Create a branch, keep changes focused, add tests for behavior changes and run the
full local validation commands before opening a pull request.
