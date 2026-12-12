# Architecture

## Overview

The toolkit is a Python package with a small Typer application as its composition
root. Domain and module code is kept outside the CLI layer so future interfaces
can reuse the same services.

```text
src/azeng/
  cli.py             CLI composition and error handling
  core/              configuration, logging and exceptions
  commands/          thin Typer command registrations
  modules/           independently extensible functional areas
  utils/             neutral shared helpers
tests/
  unit/
  integration/
```

## Design decisions

- **Typer:** strongly typed, built-in help and test support suit a Python CLI.
- **Setuptools:** minimal build tooling for a small open-source package.
- **TOML:** Python 3.11 includes a standard parser and TOML is appropriate for
  layered local configuration.
- **Thin commands:** commands parse input and call modules/core services.
- **Modules as packages:** planned capabilities remain isolated and can be added
  without expanding a central implementation.
- **Interfaces later:** Azure SDK and provider integrations should implement
  explicit interfaces rather than leaking SDK types into core logic.
- **Read-only default:** Azure operations introduced in later phases must be
  opt-in and require explicit action for modifications.
- **No Azure SDK in Phase 1:** `azeng` works offline and in environments without
  Azure credentials.

## Golden Paths

The current `python-api` starter is stored as packaged template resources and
rendered by the shared Golden Path generator; CLI commands delegate to that
generator rather than embedding application files. The Python API milestone
adds its application, tests, container files, documentation and CI as one
generated repository.

Packaged templates are discovered from versioned TOML manifests that declare
their metadata and renderable variables. The generator validates those
declarations and accepts only variables exposed by the selected template.
Discovery currently covers packaged templates; external/community sources,
organization defaults and additional CI providers remain future extension
points.

Each manifest declares `schema_version`, template `name`, semantic `version`,
`description`, and `[variables.<name>]` entries. Variables define a placeholder,
description, optional default, and validation pattern; derived values such as
`project_name` and `package_name` declare a built-in `source`. Renderable files
use the `<template-name>--<relative-path-with--separators>.tmpl` naming
convention. The CLI exposes customizable manifest variables as repeatable
`--var KEY=VALUE` options.

## Configuration

Precedence is:

1. documented defaults;
2. a TOML file passed to `config show`, or `~/.config/azeng/config.toml`;
3. `AZENG_*` environment variables.

Secret-like keys are redacted in rendered effective configuration.

## Error handling

`AzengError` is the base for expected domain failures. The CLI boundary translates
errors to a concise message and non-zero exit code. Unexpected programming errors
may be logged and should remain visible during test and development workflows.

## Testing

Pytest tests use Typer's in-process runner for commands and temporary directories
for configuration. Azure behavior is to be tested through mocked interfaces.
