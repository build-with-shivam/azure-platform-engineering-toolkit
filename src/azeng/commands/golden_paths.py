"""Golden Path CLI commands."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from azeng.core.config import load_config
from azeng.core.exceptions import ConfigurationError
from azeng.modules.golden_paths.authoring import scaffold_template
from azeng.modules.golden_paths.generator import (
    Template,
    TemplateVariable,
    discover_templates,
    generate_project,
    validate_template,
)

golden_path_app = typer.Typer(help="Generate standardized project starters.")


@golden_path_app.command("init-template")
def init_template(
    name: Annotated[
        str,
        typer.Option("--name", "-n", help="Name for the new template."),
    ],
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Template catalog directory to create or extend.",
        ),
    ] = Path("."),
) -> None:
    """Create starter files for authoring a reusable Golden Path template."""
    catalog = scaffold_template(name, output)
    typer.echo(f"Created template authoring files for '{name}' in {catalog}")
    typer.echo("Next: edit the manifest and .tmpl files; see TEMPLATE_GUIDE.md")


@golden_path_app.command("list")
def list_templates(
    template_dirs: Annotated[
        list[Path] | None,
        typer.Option(
            "--template-dir",
            help="Additional template directory; may be repeated.",
        ),
    ] = None,
) -> None:
    """List available packaged and custom project templates."""
    roots = _template_roots(template_dirs)
    templates = discover_templates(additional_roots=roots)
    if not templates:
        typer.echo("No Golden Path templates are available.")
        return

    typer.echo("Available Golden Path templates:")
    for template in templates:
        typer.echo(f"  {template.name} (v{template.version}) - {template.description}")
        variables = _customizable_variables(template)
        if variables:
            typer.echo(f"    Customizable: {', '.join(variable.name for variable in variables)}")


@golden_path_app.command("validate")
def validate(
    template: Annotated[str, typer.Argument(help="Template name to validate.")],
    name: Annotated[
        str,
        typer.Option("--name", "-n", help="Sample project name used for rendering."),
    ] = "validation-project",
    variables: Annotated[
        list[str] | None,
        typer.Option("--var", help="Template variable in KEY=VALUE format; may be repeated."),
    ] = None,
    template_dirs: Annotated[
        list[Path] | None,
        typer.Option(
            "--template-dir",
            help="Additional template directory; may be repeated.",
        ),
    ] = None,
    no_prompt: Annotated[
        bool,
        typer.Option("--no-prompt", help="Use defaults for unspecified template variables."),
    ] = False,
) -> None:
    """Validate a template manifest and its rendered files without writing a project."""
    supplied = _parse_variables(variables)
    roots = _template_roots(template_dirs)
    if not no_prompt and sys.stdin.isatty():
        template_metadata = next(
            (item for item in discover_templates(additional_roots=roots) if item.name == template),
            None,
        )
        if template_metadata is not None:
            supplied = _prompt_variables(template_metadata, supplied)

    validated = validate_template(template, name, supplied, template_dirs=roots)
    typer.echo(f"Template '{validated.name}' (v{validated.version}) is valid.")


@golden_path_app.command("generate")
def generate(
    template: Annotated[str, typer.Argument(help="Template name, e.g. python-api.")],
    name: Annotated[str, typer.Option("--name", "-n", help="Name for the new project.")],
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Parent directory where the new project directory will be created.",
        ),
    ] = Path("."),
    variables: Annotated[
        list[str] | None,
        typer.Option("--var", help="Template variable in KEY=VALUE format; may be repeated."),
    ] = None,
    template_dirs: Annotated[
        list[Path] | None,
        typer.Option(
            "--template-dir",
            help="Additional template directory; may be repeated.",
        ),
    ] = None,
    no_prompt: Annotated[
        bool,
        typer.Option("--no-prompt", help="Use defaults for unspecified template variables."),
    ] = False,
) -> None:
    """Generate a project from a built-in or custom template without overwriting files."""
    supplied = _parse_variables(variables)
    roots = _template_roots(template_dirs)
    if not no_prompt and sys.stdin.isatty():
        template_metadata = next(
            (item for item in discover_templates(additional_roots=roots) if item.name == template),
            None,
        )
        if template_metadata is not None:
            supplied = _prompt_variables(template_metadata, supplied)

    destination = generate_project(
        template,
        name,
        output,
        supplied,
        template_dirs=roots,
    )
    typer.echo(f"Created {template} project at {destination}")
    typer.echo(f"Next: cd {destination} && python -m pip install -e '.[dev]'")


def _customizable_variables(template: Template) -> tuple[TemplateVariable, ...]:
    return tuple(variable for variable in template.variables if variable.source is None)


def _template_roots(additional_dirs: list[Path] | None) -> tuple[Path, ...]:
    config, _ = load_config()
    golden_paths = config.get("golden_paths", {})
    if not isinstance(golden_paths, dict):
        raise ConfigurationError("The 'golden_paths' configuration must be a TOML table.")

    configured_dirs = golden_paths.get("template_dirs", [])
    if not isinstance(configured_dirs, list) or any(
        not isinstance(directory, str) or not directory.strip() for directory in configured_dirs
    ):
        raise ConfigurationError("'golden_paths.template_dirs' must be a list of paths.")

    roots: list[Path] = []
    for directory in [*configured_dirs, *(str(path) for path in additional_dirs or [])]:
        root = Path(directory).expanduser().resolve()
        if not root.is_dir():
            raise ConfigurationError(
                f"Template directory does not exist or is not a directory: {root}"
            )
        if root not in roots:
            roots.append(root)
    return tuple(roots)


def _prompt_variables(template: Template, supplied: dict[str, str]) -> dict[str, str]:
    values = supplied.copy()
    for variable in _customizable_variables(template):
        if variable.name in values:
            continue
        prompt = variable.description
        if variable.default is None:
            values[variable.name] = typer.prompt(prompt)
        else:
            values[variable.name] = typer.prompt(
                prompt,
                default=variable.default,
                show_default=True,
            )
    return values


def _parse_variables(assignments: list[str] | None) -> dict[str, str]:
    variables: dict[str, str] = {}
    for assignment in assignments or []:
        key, separator, value = assignment.partition("=")
        if not separator or not key:
            raise typer.BadParameter("Template variables must use KEY=VALUE format.")
        if key in variables:
            raise typer.BadParameter(f"Template variable '{key}' was provided more than once.")
        variables[key] = value
    return variables
