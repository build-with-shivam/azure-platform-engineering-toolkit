"""Scaffold files for authoring custom Golden Path templates."""

from __future__ import annotations

from pathlib import Path

from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import TEMPLATE_NAME_PATTERN

TEMPLATE_GUIDE = """\
# Authoring azeng Golden Paths

This directory is a template catalog. Each template has a versioned manifest
and one or more `.tmpl` files. `azeng golden-path init-template` creates
starter files for another template in this directory.

## 1. Complete the manifest

Edit `{template_name}--manifest.toml`:

- Set `version` to the template's semantic version and replace the TODO
  description.
- Add variables under `[variables.<name>]`. Each variable needs a unique
  `placeholder` and human-readable `description`. Custom variables must also
  declare a `pattern` or `item_pattern`; `default` is optional.
- Use `source = "project_name"` or `source = "package_name"` for values derived
  from the generated project name. These variables are not user-editable.

Use `--var KEY=VALUE` when generating a project to supply custom variable
values. Unrecognized variables and values outside their declared pattern are
rejected.

## 2. Add project files

Name files `<template-name>--<output-path>.tmpl`. Separate output path
components with `--`; for example,
`{template_name}--src--service--main.py.tmpl` renders to
`src/service/main.py`. Put declared placeholders in file contents or path
components. Undeclared placeholders and unsafe output paths are rejected.

## 3. Optional manifest features

- For comma-separated values, set `item_pattern` on a variable and declare an
  `[expansions.<name>]` entry with its placeholder and source variable. Use the
  expansion placeholder in an output path to render one file per item.
- Use `[conditional_files]` entries to include a file only when a declared
  variable equals a specified value.
- Keep all files for one template in this catalog directory. Template names
  must be unique across built-in and configured catalogs.

## 4. Validate and use the template

From the toolkit repository or an installed `azeng` environment, run:

```bash
azeng golden-path list --template-dir .
azeng golden-path validate {template_name} --template-dir . --no-prompt
azeng golden-path generate {template_name} --name sample --output ./generated \\
  --template-dir . --no-prompt
```

Validation checks the manifest and renders all template files in memory without
creating a project directory. Supply `--var KEY=VALUE` for required variables
that do not have defaults.

Generated projects are written to a new `<output>/<name>` directory; existing
projects are never overwritten. After validation, add this catalog directory
to `golden_paths.template_dirs` in `~/.config/azeng/config.toml` to make its
templates available without passing `--template-dir`.
"""


def scaffold_template(template_name: str, output: Path) -> Path:
    """Create authoring starter files in a template catalog directory."""
    if not TEMPLATE_NAME_PATTERN.fullmatch(template_name):
        raise AzengError(
            "Template name must start with a lowercase letter and contain only "
            "lowercase letters, numbers, and hyphens."
        )

    catalog = output.expanduser()
    try:
        catalog.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise AzengError(f"Could not create template catalog directory {catalog}: {exc}") from exc

    files = {
        catalog / f"{template_name}--manifest.toml": f'''schema_version = 1
name = "{template_name}"
version = "0.1.0"
description = "TODO: Describe the generated project."

[variables.project_name]
placeholder = "__PROJECT_NAME__"
description = "Normalized project name derived from --name."
pattern = "^[a-z][a-z0-9-]{{0,62}}$"
source = "project_name"

[variables.service_description]
placeholder = "__SERVICE_DESCRIPTION__"
description = "Short description for the generated service."
default = "TODO: Describe this service."
pattern = "^[A-Za-z0-9][A-Za-z0-9 .,():/&-]{{0,119}}$"
''',
        catalog / f"{template_name}--README.md.tmpl": """\
# __PROJECT_NAME__

__SERVICE_DESCRIPTION__
""",
    }
    guide_path = catalog / "TEMPLATE_GUIDE.md"
    if not guide_path.exists() and not guide_path.is_symlink():
        files[guide_path] = TEMPLATE_GUIDE.format(template_name=template_name)

    existing = [path for path in files if path.exists() or path.is_symlink()]
    if existing:
        names = ", ".join(str(path) for path in existing)
        raise AzengError(f"Refusing to overwrite existing template authoring files: {names}")

    try:
        for path, content in files.items():
            with path.open("x", encoding="utf-8") as file:
                file.write(content)
    except OSError as exc:
        raise AzengError(
            f"Could not finish scaffolding template '{template_name}' in {catalog}; "
            f"some files may have been created: {exc}"
        ) from exc

    return catalog
