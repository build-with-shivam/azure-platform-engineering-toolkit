"""Create infrastructure repositories from Golden Path templates."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import generate_project
from azeng.modules.repositories.github import (
    authenticated_github_owners,
    check_github_authentication,
    create_github_repository,
)

repo_app = typer.Typer(help="Create and configure infrastructure repositories.")
rs_app = typer.Typer(help="Create and configure infrastructure repositories (short command).")
REPOSITORY_TEMPLATES = {
    "bicep": "infra-bicep",
    "terraform": "infra-terraform",
}


@repo_app.command("scaffold")
def scaffold_repository(
    backend: Annotated[
        str,
        typer.Argument(help="Infrastructure template to use: bicep or terraform."),
    ],
    name: Annotated[
        str | None,
        typer.Option("--name", "-n", help="Name for the new repository."),
    ] = None,
    owner: Annotated[
        str | None,
        typer.Option("--owner", help="GitHub username or organization that will own the repo."),
    ] = None,
    visibility: Annotated[
        str | None,
        typer.Option("--visibility", help="Repository visibility: private or public."),
    ] = None,
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Parent directory where the local repository will be created.",
        ),
    ] = Path("."),
    no_prompt: Annotated[
        bool,
        typer.Option(
            "--no-prompt",
            help="Require options instead of prompting for missing values.",
        ),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Create the repository without a final confirmation."),
    ] = False,
) -> None:
    """Scaffold locally, create a GitHub repository, push, and protect main."""
    _create_repository(backend, name, owner, visibility, output, no_prompt, yes)


@rs_app.command("bicep")
def scaffold_bicep_repository(
    name: Annotated[str | None, typer.Option("--name", "-n")] = None,
    owner: Annotated[str | None, typer.Option("--owner")] = None,
    visibility: Annotated[str | None, typer.Option("--visibility")] = None,
    output: Annotated[Path, typer.Option("--output", "-o")] = Path("."),
    no_prompt: Annotated[bool, typer.Option("--no-prompt")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y")] = False,
) -> None:
    """Create a Bicep repository (short form of 'repo scaffold bicep')."""
    _create_repository("bicep", name, owner, visibility, output, no_prompt, yes)


@rs_app.command("terraform")
def scaffold_terraform_repository(
    name: Annotated[str | None, typer.Option("--name", "-n")] = None,
    owner: Annotated[str | None, typer.Option("--owner")] = None,
    visibility: Annotated[str | None, typer.Option("--visibility")] = None,
    output: Annotated[Path, typer.Option("--output", "-o")] = Path("."),
    no_prompt: Annotated[bool, typer.Option("--no-prompt")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y")] = False,
) -> None:
    """Create a Terraform repository (short form of 'repo scaffold terraform')."""
    _create_repository("terraform", name, owner, visibility, output, no_prompt, yes)


def _create_repository(
    backend: str,
    name: str | None,
    owner: str | None,
    visibility: str | None,
    output: Path,
    no_prompt: bool,
    yes: bool,
) -> None:
    template_name = REPOSITORY_TEMPLATES.get(backend)
    if template_name is None:
        supported = ", ".join(REPOSITORY_TEMPLATES)
        raise typer.BadParameter(f"Choose one of: {supported}.", param_hint="backend")

    interactive = sys.stdin.isatty() and not no_prompt
    resolved_name = name or _prompt_required("Repository name", interactive)
    resolved_owner = owner or _prompt_owner(interactive)
    resolved_visibility = visibility or _prompt_visibility(interactive)
    if resolved_visibility not in {"private", "public"}:
        raise typer.BadParameter("--visibility must be 'private' or 'public'.")
    check_github_authentication()
    if not yes and not sys.stdin.isatty():
        raise AzengError(
            "Repository creation requires confirmation in a non-interactive terminal. "
            "Rerun with --yes after reviewing the options."
        )

    if not yes and not typer.confirm(
        f"Create {resolved_visibility} GitHub repository "
        f"'{resolved_owner}/{resolved_name}' from the {backend} template?",
        default=False,
    ):
        typer.echo("Repository creation cancelled.")
        return

    destination = generate_project(template_name, resolved_name, output)
    repository_url = create_github_repository(
        destination,
        destination.name,
        resolved_owner,
        resolved_visibility,
    )
    typer.echo(f"Created {backend} repository: {repository_url}")
    typer.echo(f"Local checkout: {destination}")
    typer.echo("Branch strategy: short-lived branches and pull requests into protected main.")


def _prompt_required(label: str, interactive: bool) -> str:
    if not interactive:
        raise typer.BadParameter(
            "Pass --name when running without an interactive terminal.",
            param_hint="--name",
        )
    return typer.prompt(label)


def _prompt_owner(interactive: bool) -> str:
    if not interactive:
        raise typer.BadParameter(
            "Pass --owner when running without an interactive terminal.",
            param_hint="--owner",
        )
    owners = authenticated_github_owners()
    typer.echo(f"Authenticated GitHub user and organizations: {', '.join(owners)}")
    return typer.prompt("Repository owner", default=owners[0])


def _prompt_visibility(interactive: bool) -> str:
    if not interactive:
        raise typer.BadParameter(
            "Pass --visibility when running without an interactive terminal.",
            param_hint="--visibility",
        )
    return typer.prompt("Repository visibility (private/public)", default="private")
