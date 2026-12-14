"""Provider interface and Azure CLI Bicep deployment implementation."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from azeng.core.exceptions import AzengError


@dataclass(frozen=True)
class AzureSubscription:
    """The Azure subscription selected for a deployment."""

    id: str
    name: str


@dataclass(frozen=True)
class DeploymentRequest:
    """Inputs required by an infrastructure deployment provider."""

    subscription_id: str
    deployment_name: str
    location: str
    project_directory: Path
    parameters: Mapping[str, str]


class InfrastructureProvider(Protocol):
    """Provider contract for previewing and deploying infrastructure."""

    def resolve_subscription(self, subscription_id: str | None) -> AzureSubscription: ...

    def preview(self, request: DeploymentRequest) -> str: ...

    def deploy(self, request: DeploymentRequest) -> None: ...


class AzureCliBicepProvider:
    """Deploy Bicep templates through the user's Azure CLI authentication."""

    def resolve_subscription(self, subscription_id: str | None) -> AzureSubscription:
        if shutil.which("az") is None:
            raise AzengError("Azure CLI is required. Install it and run 'az login' first.")

        command = ["az", "account", "show", "--output", "json", "--only-show-errors"]
        if subscription_id:
            command.extend(["--subscription", subscription_id])
        output = self._run(command, "read the active Azure subscription")
        try:
            account = json.loads(output)
        except json.JSONDecodeError as exc:
            raise AzengError("Azure CLI returned invalid subscription information.") from exc

        if not isinstance(account, dict):
            raise AzengError("Azure CLI returned invalid subscription information.")
        account_id = account.get("id")
        account_name = account.get("name")
        if not isinstance(account_id, str) or not account_id:
            raise AzengError("Azure CLI did not return an active subscription. Run 'az login'.")
        if not isinstance(account_name, str) or not account_name:
            account_name = account_id
        return AzureSubscription(id=account_id, name=account_name)

    def preview(self, request: DeploymentRequest) -> str:
        return self._run(
            self._deployment_command("what-if", request, output="table"),
            "preview the Azure deployment",
        )

    def deploy(self, request: DeploymentRequest) -> None:
        self._run(
            self._deployment_command("create", request, output="none"),
            "deploy Azure infrastructure",
        )

    @staticmethod
    def _deployment_command(
        action: str,
        request: DeploymentRequest,
        output: str,
    ) -> list[str]:
        template_file = request.project_directory / "infra/bicep/main.bicep"
        environment_name = request.parameters.get("environmentName", "dev")
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,15}", environment_name):
            raise AzengError("Deployment environment is invalid.")
        parameter_file = (
            request.project_directory / "infra/bicep/parameters" / f"{environment_name}.bicepparam"
        )
        if not parameter_file.is_file():
            raise AzengError(
                f"Environment '{environment_name}' is not configured in this VM project. "
                "Add its .bicepparam file or generate a new scaffold with "
                "--environments including this environment."
            )
        parameters = [str(parameter_file)]
        parameters.extend(f"{key}={value}" for key, value in request.parameters.items())
        return [
            "az",
            "deployment",
            "sub",
            action,
            "--name",
            request.deployment_name,
            "--location",
            request.location,
            "--template-file",
            str(template_file),
            "--parameters",
            *parameters,
            "--subscription",
            request.subscription_id,
            "--output",
            output,
            "--only-show-errors",
        ]

    @staticmethod
    def _run(command: list[str], action: str) -> str:
        use_shell = False
        if os.name == "nt":
            executable = shutil.which(command[0])
            if executable and executable.lower().endswith((".cmd", ".bat")):
                # Windows Azure CLI installs a batch-file shim that must run through a shell.
                command = [executable, *command[1:]]
                use_shell = True

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                check=False,
                shell=use_shell,
                text=True,
            )
        except OSError as exc:
            raise AzengError(f"Could not {action}: {exc}") from exc

        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            message = f"Azure CLI failed to {action}."
            if detail:
                message = f"{message} {detail}"
            raise AzengError(message)
        return result.stdout.strip()
