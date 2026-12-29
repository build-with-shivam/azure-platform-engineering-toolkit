import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from azeng.cli import app
from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import generate_project
from azeng.modules.repositories.github import (
    authenticated_github_owners,
    create_github_repository,
)

runner = CliRunner()
ANSI_SGR_PATTERN = re.compile(r"\x1b\[[0-9;]*m")


def _plain_output(output: str) -> str:
    return ANSI_SGR_PATTERN.sub("", output)


@pytest.mark.parametrize(
    ("alias", "arguments", "template"),
    [
        ("rs", ["bicep"], "infra-bicep"),
        ("repo", ["scaffold", "terraform"], "infra-terraform"),
    ],
)
def test_repo_scaffold_command_creates_selected_github_template(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    alias: str,
    arguments: list[str],
    template: str,
):
    created = {}

    def fake_generate(template_name, name, output):
        created["template"] = template_name
        created["name"] = name
        created["output"] = output
        return tmp_path / "infra-project"

    def fake_create(project_directory, repository_name, owner, visibility):
        created["repo"] = (project_directory, repository_name, owner, visibility)
        return "https://github.com/acme/infra-project"

    monkeypatch.setattr("azeng.commands.repositories.generate_project", fake_generate)
    monkeypatch.setattr("azeng.commands.repositories.check_github_authentication", lambda: None)
    monkeypatch.setattr("azeng.commands.repositories.create_github_repository", fake_create)
    result = runner.invoke(
        app,
        [
            alias,
            *arguments,
            "--name",
            "infra-project",
            "--owner",
            "acme",
            "--visibility",
            "private",
            "--output",
            str(tmp_path),
            "--yes",
        ],
    )

    assert result.exit_code == 0
    assert created["template"] == template
    assert created["name"] == "infra-project"
    assert created["repo"] == (
        tmp_path / "infra-project",
        "infra-project",
        "acme",
        "private",
    )
    assert "https://github.com/acme/infra-project" in result.stdout
    assert "protected main" in result.stdout


def test_repo_scaffold_requires_options_in_noninteractive_terminal(tmp_path: Path):
    result = runner.invoke(
        app,
        ["rs", "bicep", "--output", str(tmp_path), "--yes"],
    )

    assert result.exit_code != 0
    assert "--name" in _plain_output(result.output)


def test_repo_scaffold_rejects_invalid_visibility(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "rs",
            "bicep",
            "--name",
            "infra-project",
            "--owner",
            "acme",
            "--visibility",
            "internal",
            "--output",
            str(tmp_path),
            "--yes",
        ],
    )

    assert result.exit_code != 0
    assert "--visibility must be 'private' or 'public'" in _plain_output(result.output)


@pytest.mark.parametrize(
    ("template", "required_paths"),
    [
        (
            "infra-bicep",
            [
                ".github/workflows/ci.yml",
                ".github/pull_request_template.md",
                "infra/bicep/main.bicep",
                "CONTRIBUTING.md",
            ],
        ),
        (
            "infra-terraform",
            [
                ".github/workflows/ci.yml",
                ".github/pull_request_template.md",
                "infra/terraform/main.tf",
                "infra/terraform/providers.tf",
                "CONTRIBUTING.md",
            ],
        ),
    ],
)
def test_infrastructure_templates_generate_complete_repository_scaffolds(
    tmp_path: Path,
    template: str,
    required_paths: list[str],
):
    project = generate_project(template, "infra-project", tmp_path)

    for required_path in required_paths:
        assert (project / required_path).is_file()
    assert "infra-project infrastructure" in (project / "README.md").read_text(encoding="utf-8")
    assert "main" in (project / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for generated_file in project.rglob("*"):
        if generated_file.is_file():
            assert "__PROJECT_NAME__" not in generated_file.read_text(encoding="utf-8")


def test_authenticated_github_owners_includes_user_and_organizations(monkeypatch):
    responses = [
        SimpleNamespace(returncode=0, stdout="", stderr=""),
        SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"login": "alice", "id": 123, "name": "Alice"}),
            stderr="",
        ),
        SimpleNamespace(returncode=0, stdout="team-one\nteam-two\n", stderr=""),
    ]
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return responses.pop(0)

    monkeypatch.setattr("azeng.modules.repositories.github.shutil.which", lambda _: "/usr/bin/gh")
    monkeypatch.setattr("azeng.modules.repositories.github.subprocess.run", fake_run)

    assert authenticated_github_owners() == ("alice", "team-one", "team-two")
    assert calls[0][0] == ["gh", "auth", "status"]
    assert calls[0][1]["timeout"] == 120


def test_create_github_repository_initializes_pushes_and_protects_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    commands = []

    def fake_run(command, **kwargs):
        commands.append((command, kwargs))
        if command[:3] == ["gh", "api", "user"]:
            return SimpleNamespace(
                returncode=0,
                stdout=json.dumps({"login": "alice", "id": 123, "name": "Alice"}),
                stderr="",
            )
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("azeng.modules.repositories.github.shutil.which", lambda _: "/usr/bin/tool")
    monkeypatch.setattr("azeng.modules.repositories.github.subprocess.run", fake_run)

    url = create_github_repository(tmp_path, "infra-project", "acme", "private")

    assert url == "https://github.com/acme/infra-project"
    assert ["git", "-C", str(tmp_path.resolve()), "init", "--initial-branch=main"] == commands[2][0]
    assert commands[4][0][-1] == "123+alice@users.noreply.github.com"
    create_command = next(
        command for command, _ in commands if command[:3] == ["gh", "repo", "create"]
    )
    default_branch_command = next(
        command for command, _ in commands if command[:3] == ["gh", "repo", "edit"]
    )
    assert "acme/infra-project" in create_command
    assert "--private" in create_command
    assert "--source" in create_command
    assert "--push" in create_command
    assert default_branch_command[-2:] == ["--default-branch", "main"]
    protection_call = commands[-1]
    assert protection_call[0][-3:] == [
        "repos/acme/infra-project/branches/main/protection",
        "--input",
        "-",
    ]
    protection = json.loads(protection_call[1]["input"])
    assert protection["required_pull_request_reviews"]["required_approving_review_count"] == 0
    assert protection["allow_force_pushes"] is False
    assert protection["required_linear_history"] is True


def test_branch_protection_failure_reports_created_repository(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    def fake_run(command, **kwargs):
        assert kwargs["capture_output"] is True
        if command[-2:] == ["--input", "-"]:
            return SimpleNamespace(returncode=1, stdout="", stderr="Upgrade your GitHub plan")
        if command[:3] == ["gh", "api", "user"]:
            stdout = json.dumps({"login": "alice", "id": 123, "name": "Alice"})
        else:
            stdout = ""
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr("azeng.modules.repositories.github.shutil.which", lambda _: "/usr/bin/tool")
    monkeypatch.setattr("azeng.modules.repositories.github.subprocess.run", fake_run)

    with pytest.raises(AzengError, match="Repository https://github.com/acme/infra-project"):
        create_github_repository(tmp_path, "infra-project", "acme", "private")
