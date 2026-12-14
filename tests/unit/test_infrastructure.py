import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from azeng.cli import app
from azeng.core.exceptions import AzengError
from azeng.modules.infrastructure.deployment import (
    AzureCliBicepProvider,
    AzureSubscription,
    DeploymentRequest,
)
from azeng.modules.infrastructure.vm import (
    create_or_reuse_vm_project,
    scaffold_vm_project,
    validate_vm_inputs,
)

runner = CliRunner()


def test_scaffold_vm_creates_standalone_bicep_project(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "infra",
            "scaffold",
            "vm",
            "--name",
            "build-agent",
            "--output",
            str(tmp_path),
            "--environments",
            "dev,prod",
            "--no-prompt",
        ],
    )

    project = tmp_path / "build-agent"
    assert result.exit_code == 0
    assert "No Azure resources were deployed" in result.stdout
    assert (project / "azeng.toml").is_file()
    assert (project / "infra/bicep/main.bicep").is_file()
    assert (project / "infra/bicep/modules/vm.bicep").is_file()
    assert (project / "infra/bicep/parameters/dev.bicepparam").is_file()
    assert (project / "infra/bicep/parameters/prod.bicepparam").is_file()
    assert (project / ".github/workflows/ci.yml").is_file()
    main_template = (project / "infra/bicep/main.bicep").read_text(encoding="utf-8")
    vm_template = (project / "infra/bicep/modules/vm.bicep").read_text(encoding="utf-8")
    parameters = (project / "infra/bicep/parameters/dev.bicepparam").read_text(encoding="utf-8")
    assert "targetScope = 'subscription'" in main_template
    assert "azeng" in main_template
    assert "avm/res/compute/virtual-machine:0.23.0" in vm_template
    assert "TrustedLaunch" in vm_template
    assert "disablePasswordAuthentication: true" in vm_template
    assert "publicIpEnabled = false" in parameters
    assert "__PROJECT_NAME__" not in main_template
    assert "__LOCATION__" not in parameters


def test_create_vm_reuses_user_modified_bicep_project(tmp_path: Path):
    project = scaffold_vm_project("build-agent", tmp_path)
    vm_module = project / "infra/bicep/modules/vm.bicep"
    vm_module.write_text(
        vm_module.read_text(encoding="utf-8") + "\n// User customization\n",
        encoding="utf-8",
    )

    reused = create_or_reuse_vm_project(
        "build-agent",
        tmp_path,
        location="eastus",
        vm_size="Standard_B2s",
        environment="dev",
        purpose="General purpose VM",
    )

    assert reused == project
    assert "// User customization" in vm_module.read_text(encoding="utf-8")


def test_create_vm_previews_then_deploys_without_exposing_provider(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    key_file = tmp_path / "id_ed25519.pub"
    key_file.write_text("ssh-ed25519 YWJj test-key\n", encoding="utf-8")
    calls = []

    class FakeProvider:
        def resolve_subscription(self, subscription_id):
            calls.append(("subscription", subscription_id))
            return AzureSubscription(id="subscription-id", name="Development")

        def preview(self, request):
            calls.append(("preview", request))
            return "VM create preview"

        def deploy(self, request):
            calls.append(("deploy", request))

    monkeypatch.setattr("azeng.commands.infrastructure._get_provider", FakeProvider)
    result = runner.invoke(
        app,
        [
            "create",
            "vm",
            "--name",
            "build-agent",
            "--ssh-public-key-file",
            str(key_file),
            "--output",
            str(tmp_path),
            "--yes",
        ],
    )

    project = tmp_path / "build-agent"
    assert result.exit_code == 0
    assert "VM create preview" in result.stdout
    assert "VM 'build-agent' deployed" in result.stdout
    assert "Bicep" not in result.stdout
    assert [call[0] for call in calls] == ["subscription", "preview", "deploy"]
    request = calls[1][1]
    assert request.project_directory == project
    assert request.parameters["vmSize"] == "Standard_B2s"
    assert request.parameters["publicIpEnabled"] == "false"
    assert request.parameters["sshPublicKey"] == "ssh-ed25519 YWJj test-key"
    assert (project / "infra/bicep/modules/vm.bicep").is_file()


def test_create_vm_requires_source_cidr_for_public_ip(tmp_path: Path, monkeypatch):
    key_file = tmp_path / "id_ed25519.pub"
    key_file.write_text("ssh-ed25519 YWJj test-key\n", encoding="utf-8")
    monkeypatch.setattr(
        "azeng.commands.infrastructure._get_provider",
        lambda: pytest.fail("Azure provider must not be used for invalid inputs"),
    )

    result = runner.invoke(
        app,
        [
            "create",
            "vm",
            "--name",
            "build-agent",
            "--ssh-public-key-file",
            str(key_file),
            "--public-ip",
            "--output",
            str(tmp_path),
        ],
    )

    assert result.exit_code != 0
    assert "requires --ssh-source-cidr" in str(result.exception)


def test_create_vm_does_not_deploy_without_confirmation(tmp_path: Path, monkeypatch):
    key_file = tmp_path / "id_ed25519.pub"
    key_file.write_text("ssh-ed25519 YWJj test-key\n", encoding="utf-8")
    calls = []

    class FakeProvider:
        def resolve_subscription(self, subscription_id):
            return AzureSubscription(id="subscription-id", name="Development")

        def preview(self, request):
            calls.append("preview")
            return "VM create preview"

        def deploy(self, request):
            calls.append("deploy")

    monkeypatch.setattr("azeng.commands.infrastructure._get_provider", FakeProvider)
    result = runner.invoke(
        app,
        [
            "create",
            "vm",
            "--name",
            "build-agent",
            "--ssh-public-key-file",
            str(key_file),
            "--output",
            str(tmp_path),
        ],
    )

    assert result.exit_code != 0
    assert "Rerun with --yes" in str(result.exception)
    assert calls == ["preview"]


@pytest.mark.parametrize("source", ["0.0.0.0/0", "::/0"])
def test_vm_rejects_unrestricted_public_ssh_ranges(source: str):
    with pytest.raises(AzengError, match="entire internet"):
        validate_vm_inputs(
            name="build-agent",
            resource_group="rg-build-agent",
            location="eastus",
            vm_size="Standard_B2s",
            environment="dev",
            purpose="Build agent",
            admin_username="azureuser",
            public_ip=True,
            ssh_source_cidr=source,
        )


def test_bicep_provider_uses_subscription_scoped_preview_and_deploy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    parameter_file = tmp_path / "infra/bicep/parameters/dev.bicepparam"
    parameter_file.parent.mkdir(parents=True)
    parameter_file.write_text("using '../main.bicep'\n", encoding="utf-8")
    commands = []
    results = [
        json.dumps({"id": "subscription-id", "name": "Development"}),
        "preview output",
        "",
    ]

    def fake_run(command, **kwargs):
        commands.append(command)
        return SimpleNamespace(returncode=0, stdout=results.pop(0), stderr="")

    monkeypatch.setattr("azeng.modules.infrastructure.deployment.shutil.which", lambda _: "/az")
    monkeypatch.setattr("azeng.modules.infrastructure.deployment.subprocess.run", fake_run)
    provider = AzureCliBicepProvider()
    request = DeploymentRequest(
        subscription_id="subscription-id",
        deployment_name="azeng-test-vm-dev",
        location="eastus",
        project_directory=tmp_path,
        parameters={
            "environmentName": "dev",
            "vmName": "test-vm",
            "sshPublicKey": "ssh-ed25519 YWJj",
        },
    )

    assert provider.resolve_subscription(None) == AzureSubscription(
        "subscription-id", "Development"
    )
    assert provider.preview(request) == "preview output"
    provider.deploy(request)

    assert commands[1][0:4] == ["az", "deployment", "sub", "what-if"]
    assert commands[2][0:4] == ["az", "deployment", "sub", "create"]
    assert str(tmp_path / "infra/bicep/main.bicep") in commands[1]
    assert str(tmp_path / "infra/bicep/parameters/dev.bicepparam") in commands[1]
    assert "--subscription" in commands[1]
    assert "vmName=test-vm" in commands[1]
    assert not any(command[:3] == ["az", "account", "set"] for command in commands)


def test_bicep_provider_surfaces_cli_failure(monkeypatch: pytest.MonkeyPatch):
    def fail_run(*_args, **_kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="Not logged in")

    monkeypatch.setattr("azeng.modules.infrastructure.deployment.shutil.which", lambda _: "/az")
    monkeypatch.setattr("azeng.modules.infrastructure.deployment.subprocess.run", fail_run)

    with pytest.raises(AzengError, match="Not logged in"):
        AzureCliBicepProvider().resolve_subscription(None)


@pytest.mark.parametrize("extension", [".cmd", ".bat"])
def test_bicep_provider_runs_windows_cli_shims_through_shell(
    extension: str,
    monkeypatch: pytest.MonkeyPatch,
):
    executable = rf"C:\Program Files\Azure CLI\wbin\az{extension}"
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout="subscription", stderr="")

    monkeypatch.setattr("azeng.modules.infrastructure.deployment.os.name", "nt")
    monkeypatch.setattr(
        "azeng.modules.infrastructure.deployment.shutil.which",
        lambda _: executable,
    )
    monkeypatch.setattr("azeng.modules.infrastructure.deployment.subprocess.run", fake_run)

    result = AzureCliBicepProvider._run(["az", "account", "show"], "read the subscription")

    assert result == "subscription"
    assert calls[0][0] == [executable, "account", "show"]
    assert calls[0][1]["shell"] is True
