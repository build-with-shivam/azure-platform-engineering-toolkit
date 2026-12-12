"""VM infrastructure project creation and input validation."""

from __future__ import annotations

import ipaddress
import re
import tomllib
from pathlib import Path

from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import generate_project

VM_TEMPLATE_NAME = "azure-vm"
VM_NAME_PATTERN = re.compile(r"^[A-Za-z](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9])?$")
RESOURCE_GROUP_PATTERN = re.compile(r"^[A-Za-z0-9._()-]{1,90}$")
ENVIRONMENT_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,15}$")
LOCATION_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
VM_SIZE_PATTERN = re.compile(r"^Standard_[A-Za-z0-9_]{1,32}$")
ADMIN_USERNAME_PATTERN = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
PURPOSE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .,():/&-]{0,119}$")
PROJECT_MARKER = "azeng.toml"
REQUIRED_VM_FILES = (
    Path("infra/bicep/main.bicep"),
    Path("infra/bicep/modules/vm.bicep"),
)


def validate_vm_inputs(
    *,
    name: str,
    resource_group: str,
    location: str,
    vm_size: str,
    environment: str,
    purpose: str,
    admin_username: str,
    public_ip: bool,
    ssh_source_cidr: str | None,
) -> str | None:
    """Validate VM deployment inputs and normalize the SSH source range."""
    if not VM_NAME_PATTERN.fullmatch(name):
        raise AzengError(
            "VM name must start with a letter and contain only letters, numbers, "
            "hyphens, or underscores (up to 63 characters)."
        )
    if not RESOURCE_GROUP_PATTERN.fullmatch(resource_group):
        raise AzengError("Resource group name contains unsupported characters or is too long.")
    if not LOCATION_PATTERN.fullmatch(location):
        raise AzengError("Location must be an Azure region name such as 'eastus2'.")
    if not VM_SIZE_PATTERN.fullmatch(vm_size):
        raise AzengError("VM size must use the Azure SKU format, for example 'Standard_B2s'.")
    if not ENVIRONMENT_PATTERN.fullmatch(environment):
        raise AzengError(
            "Environment must start with a lowercase letter and contain only lowercase "
            "letters, digits, or hyphens (up to 16 characters)."
        )
    if not PURPOSE_PATTERN.fullmatch(purpose):
        raise AzengError("Purpose must be plain text up to 120 characters.")
    if not ADMIN_USERNAME_PATTERN.fullmatch(admin_username) or admin_username in {
        "root",
        "admin",
        "administrator",
        "guest",
    }:
        raise AzengError("Choose a valid, non-reserved Linux administrator username.")

    if public_ip and not ssh_source_cidr:
        raise AzengError(
            "A public IP requires --ssh-source-cidr so SSH is not exposed to all sources."
        )
    if not public_ip and ssh_source_cidr:
        raise AzengError("--ssh-source-cidr can only be used together with --public-ip.")
    if ssh_source_cidr:
        try:
            network = ipaddress.ip_network(ssh_source_cidr, strict=False)
        except ValueError as exc:
            raise AzengError("SSH source must be a valid IP address or CIDR range.") from exc
        if network.prefixlen == 0:
            raise AzengError("SSH source must not allow access from the entire internet.")
        return str(network)
    return None


def scaffold_vm_project(
    name: str,
    output: Path,
    *,
    location: str = "eastus",
    vm_size: str = "Standard_B2s",
    environments: str = "dev",
    purpose: str = "General purpose VM",
) -> Path:
    """Create a new, standalone VM Bicep project."""
    validate_vm_inputs(
        name=name,
        resource_group=f"rg-{name.lower().replace('_', '-')}",
        location=location,
        vm_size=vm_size,
        environment="dev",
        purpose=purpose,
        admin_username="azureuser",
        public_ip=False,
        ssh_source_cidr=None,
    )
    return generate_project(
        VM_TEMPLATE_NAME,
        name,
        output,
        {
            "environments": environments,
            "location": location,
            "purpose": purpose,
            "vm_size": vm_size,
        },
    )


def create_or_reuse_vm_project(
    name: str,
    output: Path,
    *,
    location: str,
    vm_size: str,
    environment: str,
    purpose: str,
) -> Path:
    """Generate a VM project once or reuse its existing, user-editable Bicep files."""
    normalized_name = name.lower().replace("_", "-")
    output_root = output.expanduser()
    current_directory = output_root.resolve()

    if _is_vm_project(current_directory, normalized_name):
        _validate_project_files(current_directory)
        return current_directory

    destination = output_root / normalized_name
    if destination.exists():
        if not _is_vm_project(destination, normalized_name):
            raise AzengError(
                f"Refusing to overwrite existing directory '{destination}'. "
                "Choose another --output location or use the existing VM project."
            )
        _validate_project_files(destination)
        return destination

    return scaffold_vm_project(
        name,
        output_root,
        location=location,
        vm_size=vm_size,
        environments=environment,
        purpose=purpose,
    )


def _is_vm_project(directory: Path, expected_name: str) -> bool:
    marker = directory / PROJECT_MARKER
    if not marker.is_file():
        return False
    try:
        document = tomllib.loads(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise AzengError(f"Could not read VM project marker '{marker}': {exc}") from exc
    return (
        document.get("template") == VM_TEMPLATE_NAME
        and document.get("project_name") == expected_name
    )


def _validate_project_files(directory: Path) -> None:
    missing = [str(path) for path in REQUIRED_VM_FILES if not (directory / path).is_file()]
    if missing:
        raise AzengError(f"VM project '{directory}' is incomplete; missing: {', '.join(missing)}.")
