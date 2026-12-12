"""Infrastructure scaffolding and deployment commands."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Annotated

import typer

from azeng.commands.golden_paths import _prompt_variables
from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import discover_templates
from azeng.modules.infrastructure.deployment import (
    AzureCliBicepProvider,
    DeploymentRequest,
    InfrastructureProvider,
)
from azeng.modules.infrastructure.vm import (
    create_or_reuse_vm_project,
    scaffold_vm_project,
    validate_vm_inputs,
)

infrastructure_app = typer.Typer(help="Scaffold reusable infrastructure projects.")
create_app = typer.Typer(help="Provision Azure infrastructure.")


@infrastructure_app.command("scaffold")
def scaffold(
    resource: Annotated[str, typer.Argument(help="Infrastructure component to scaffold: vm.")],
    name: Annotated[
        str | None,
        typer.Option("--name", "-n", help="Name used for the VM and generated project."),
    ] = None,
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Parent directory where the new project directory will be created.",
        ),
    ] = Path("."),
    location: Annotated[str | None, typer.Option(help="Azure region; default: eastus.")] = None,
    size: Annotated[str | None, typer.Option("--size", help="VM SKU; default: Standard_B2s.")] = (
        None
    ),
    environments: Annotated[
        str | None,
        typer.Option(
            "--environments",
            help="Comma-separated deployment environments; default: dev.",
        ),
    ] = None,
    purpose: Annotated[
        str | None,
        typer.Option("--purpose", help="Purpose tag applied to the VM."),
    ] = None,
    no_prompt: Annotated[
        bool,
        typer.Option("--no-prompt", help="Use defaults for unspecified values."),
    ] = False,
) -> None:
    """Generate editable infrastructure code without deploying resources."""
    _require_vm_resource(resource)
    project_name = _resolve_name(name)
    supplied = {
        key: value
        for key, value in {
            "location": location,
            "vm_size": size,
            "environments": environments,
            "purpose": purpose,
        }.items()
        if value is not None
    }

    if not no_prompt and sys.stdin.isatty():
        template = next(item for item in discover_templates() if item.name == "azure-vm")
        supplied = _prompt_variables(template, supplied)
    destination = scaffold_vm_project(
        project_name,
        output,
        location=supplied.get("location", "eastus"),
        vm_size=supplied.get("vm_size", "Standard_B2s"),
        environments=supplied.get("environments", "dev"),
        purpose=supplied.get("purpose", "General purpose VM"),
    )
    typer.echo(f"Created VM infrastructure project at {destination}")
    typer.echo("No Azure resources were deployed.")


@create_app.command("vm")
def create_vm(
    name: Annotated[
        str | None,
        typer.Option("--name", "-n", help="Name for the VM and generated project."),
    ] = None,
    subscription: Annotated[
        str | None,
        typer.Option("--subscription", help="Azure subscription ID; defaults to az CLI context."),
    ] = None,
    resource_group: Annotated[
        str | None,
        typer.Option("--resource-group", help="Resource group; default: rg-<vm-name>."),
    ] = None,
    location: Annotated[
        str | None,
        typer.Option("--location", help="Azure region; default: eastus."),
    ] = None,
    size: Annotated[
        str | None,
        typer.Option("--size", help="VM SKU; default: Standard_B2s."),
    ] = None,
    environment: Annotated[
        str | None,
        typer.Option("--environment", help="Deployment environment; default: dev."),
    ] = None,
    purpose: Annotated[
        str | None,
        typer.Option("--purpose", help="Purpose tag applied to the VM."),
    ] = None,
    admin_username: Annotated[
        str | None,
        typer.Option("--admin-username", help="Linux admin user; default: azureuser."),
    ] = None,
    ssh_public_key_file: Annotated[
        Path | None,
        typer.Option(
            "--ssh-public-key-file",
            help="Public SSH key file; defaults to ~/.ssh/id_ed25519.pub or id_rsa.pub.",
        ),
    ] = None,
    public_ip: Annotated[
        bool,
        typer.Option("--public-ip", help="Create a public IP; requires --ssh-source-cidr."),
    ] = False,
    ssh_source_cidr: Annotated[
        str | None,
        typer.Option(
            "--ssh-source-cidr",
            help="Source IP/CIDR allowed to SSH when using --public-ip.",
        ),
    ] = None,
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Parent directory for saved deployment project files; default: current directory.",
        ),
    ] = Path("."),
    yes: Annotated[
        bool,
        typer.Option("--yes", help="Deploy after what-if without interactive confirmation."),
    ] = False,
) -> None:
    """Deploy a VM after previewing the Azure changes."""
    vm_name = _resolve_name(name)
    resolved_location = _prompt_or_default(location, "Azure region", "eastus")
    resolved_size = _prompt_or_default(size, "VM size", "Standard_B2s")
    resolved_environment = _prompt_or_default(environment, "Environment", "dev")
    resolved_purpose = _prompt_or_default(purpose, "Purpose", "General purpose VM")
    resolved_admin = _prompt_or_default(admin_username, "Linux admin username", "azureuser")
    resolved_resource_group = resource_group or f"rg-{vm_name.lower().replace('_', '-')}"
    normalized_source = validate_vm_inputs(
        name=vm_name,
        resource_group=resolved_resource_group,
        location=resolved_location,
        vm_size=resolved_size,
        environment=resolved_environment,
        purpose=resolved_purpose,
        admin_username=resolved_admin,
        public_ip=public_ip,
        ssh_source_cidr=ssh_source_cidr,
    )
    public_key = _read_ssh_public_key(ssh_public_key_file)

    provider = _get_provider()
    azure_subscription = provider.resolve_subscription(subscription)
    project = create_or_reuse_vm_project(
        vm_name,
        output,
        location=resolved_location,
        vm_size=resolved_size,
        environment=resolved_environment,
        purpose=resolved_purpose,
    )
    normalized_name = vm_name.lower().replace("_", "-")
    request = DeploymentRequest(
        subscription_id=azure_subscription.id,
        deployment_name=f"azeng-{normalized_name[:24]}-{resolved_environment[:10]}",
        location=resolved_location,
        project_directory=project,
        parameters={
            "resourceGroupName": resolved_resource_group,
            "vmName": normalized_name,
            "location": resolved_location,
            "vmSize": resolved_size,
            "environmentName": resolved_environment,
            "purpose": resolved_purpose,
            "adminUsername": resolved_admin,
            "sshPublicKey": public_key,
            "publicIpEnabled": str(public_ip).lower(),
            "sshAllowedSourceCidr": normalized_source or "",
        },
    )

    typer.echo(
        f"Previewing VM deployment to subscription '{azure_subscription.name}' "
        f"and resource group '{resolved_resource_group}'."
    )
    preview = provider.preview(request)
    if preview:
        typer.echo(preview)

    if not yes:
        if not sys.stdin.isatty():
            raise AzengError(
                "Deployment was previewed but not applied. Rerun with --yes after reviewing "
                "the changes."
            )
        if not typer.confirm(
            f"Deploy VM '{vm_name}' to '{resolved_resource_group}'?",
            default=False,
        ):
            typer.echo(f"Deployment cancelled. Project files are saved at {project}.")
            return

    provider.deploy(request)
    typer.echo(f"VM '{vm_name}' deployed to '{resolved_resource_group}' in '{resolved_location}'.")
    typer.echo(f"Deployment project files saved at {project}.")
    if not public_ip:
        typer.echo("No public IP was created; connect through an approved private network path.")


def _get_provider() -> InfrastructureProvider:
    return AzureCliBicepProvider()


def _require_vm_resource(resource: str) -> None:
    if resource != "vm":
        raise typer.BadParameter("Only the 'vm' infrastructure component is currently available.")


def _resolve_name(name: str | None) -> str:
    if name:
        return name
    if not sys.stdin.isatty():
        raise typer.BadParameter("Pass --name when running without an interactive terminal.")
    return typer.prompt("VM name", default="azeng-vm")


def _prompt_or_default(value: str | None, prompt: str, default: str) -> str:
    if value is not None:
        return value
    if sys.stdin.isatty():
        return typer.prompt(prompt, default=default, show_default=True)
    return default


def _read_ssh_public_key(path: Path | None) -> str:
    selected = path.expanduser() if path is not None else _default_ssh_key_path()
    if selected is None or not selected.is_file():
        if sys.stdin.isatty():
            selected = Path(
                typer.prompt(
                    "Path to your SSH public key",
                    default=str(Path.home() / ".ssh/id_ed25519.pub"),
                )
            ).expanduser()
        if selected is None or not selected.is_file():
            raise AzengError(
                "SSH public key file not found. Create one with "
                "'ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519' or pass "
                "--ssh-public-key-file."
            )

    try:
        key = selected.read_text(encoding="utf-8").splitlines()[0].strip()
    except (OSError, UnicodeError, IndexError) as exc:
        raise AzengError(f"Could not read SSH public key file '{selected}'.") from exc
    parts = key.split()
    if (
        len(parts) < 2
        or not parts[0].startswith(("ssh-", "ecdsa-sha2-", "sk-ssh-", "sk-ecdsa-"))
        or re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", parts[1]) is None
    ):
        raise AzengError(f"File '{selected}' does not contain a valid SSH public key.")
    return key


def _default_ssh_key_path() -> Path | None:
    for candidate in (
        Path.home() / ".ssh/id_ed25519.pub",
        Path.home() / ".ssh/id_rsa.pub",
    ):
        if candidate.is_file():
            return candidate
    return None
