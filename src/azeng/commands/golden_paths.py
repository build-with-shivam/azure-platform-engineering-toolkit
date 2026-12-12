"""Golden Path CLI commands."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from azeng.modules.golden_paths.generator import (
    Template,
    TemplateVariable,
    discover_templates,
    generate_project,
)

golden_path_app = typer.Typer(help="Generate standardized project starters.")


@golden_path_app.command("list")
def list_templates() -> None:
    """List available packaged project templates."""
    templates = discover_templates()
    if not templates:
        typer.echo("No Golden Path templates are available.")
        return

    typer.echo("Available Golden Path templates:")
    for template in templates:
        typer.echo(f"  {template.name} (v{template.version}) - {template.description}")
        variables = _customizable_variables(template)
        if variables:
            typer.echo(f"    Customizable: {', '.join(variable.name for variable in variables)}")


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
    no_prompt: Annotated[
        bool,
        typer.Option("--no-prompt", help="Use defaults for unspecified template variables."),
    ] = False,
) -> None:
    """Generate a project from a packaged template without overwriting files."""
    supplied = _parse_variables(variables)
    if not no_prompt and sys.stdin.isatty():
        template_metadata = next(
            (item for item in discover_templates() if item.name == template),
            None,
        )
        if template_metadata is not None:
            supplied = _prompt_variables(template_metadata, supplied)

    destination = generate_project(template, name, output, supplied)
    typer.echo(f"Created {template} project at {destination}")
    typer.echo(f"Next: cd {destination} && python -m pip install -e '.[dev]'")


def _customizable_variables(template: Template) -> tuple[TemplateVariable, ...]:
    return tuple(variable for variable in template.variables if variable.source is None)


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
