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

## Run validation

```bash
pytest
ruff check .
ruff format --check .
```

## Development workflow

Create a branch, keep changes focused, add tests for behavior changes and run the
full local validation commands before opening a pull request.
