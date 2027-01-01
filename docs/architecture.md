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
their metadata, renderable variables, and optional conditional files. The
generator validates those declarations and accepts only variables exposed by
the selected template. The Python API manifest selects GitHub Actions by
default or Azure Pipelines through a declared CI provider variable. Discovery
includes packaged templates and local custom template directories supplied by
the user configuration, `AZENG_GOLDEN_PATHS_TEMPLATE_DIRS`, or the
`--template-dir` option. All sources use the same manifest validation and
rendering contract. Duplicate names across sources fail discovery rather than
silently shadowing a template. A remote registry and richer organization-wide
defaults remain future extensions. `azeng golden-path init-template` creates
starter manifest and template files, along with an authoring guide, in a
catalog directory.
`azeng golden-path validate` applies the same variable resolution and rendering
checks as generation but does not write files, so template authors can verify
their manifests and rendered paths before publishing a catalog.

Each manifest declares `schema_version`, template `name`, semantic `version`,
`description`, and `[variables.<name>]` entries. Variables define a placeholder,
description, optional default, and validation pattern; derived values such as
`project_name` and `package_name` declare a built-in `source`. Renderable files
use the `<template-name>--<relative-path-with--separators>.tmpl` naming
convention. The CLI exposes customizable manifest variables as repeatable
`--var KEY=VALUE` options. List variables may define `item_pattern`; manifest
expansions can render files once per list item, which is used to create
environment-specific Bicep parameter files. Conditional file declarations
select provider-specific pipeline definitions from the same Golden Path without
duplicating application scaffolding.

The Python API also includes an opt-in Azure Container Apps deployment path.
Pinned AVM modules provision the registry, managed environment and user-assigned
image-pull identity; a separate template assigns `AcrPull` and deploys the app.
Purpose and environment configuration drive resource tags and environment-aware
names. Separate foundation and app `.bicepparam` files are generated for each
configured environment. The deployment script uses the developer's Azure CLI
login, previews changes with `what-if`, and prompts before deployments and
remote image builds. Runtime registry access uses managed identity, not registry
admin credentials. The foundation also provisions a Log Analytics workspace
and workspace-based Application Insights, routes Container Apps environment
logs and metrics with diagnostic settings, and grants the app identity
`Monitoring Metrics Publisher`. The Python service uses the Microsoft
OpenTelemetry Distro and Entra-based managed identity authentication when an
Application Insights connection string is configured. No alert action group is
created until a notification target is selected. GitHub Actions OIDC deployment
is a later extension; generated CI validates Bicep and parameter files without
Azure credentials.

The standalone `azure-vm` Golden Path uses the same manifest-driven renderer to
produce an editable Bicep project. `azeng infra scaffold vm` only writes source
files; `azeng create vm` submits the same project through an infrastructure
provider interface. The initial provider uses the user's Azure CLI login and a
pinned AVM module, runs subscription-scoped what-if, and requires confirmation
before deployment. The CLI does not change the active Azure subscription. Bicep
is the only implemented provider today; Terraform and other engines remain
future adapters, not current capabilities.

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
