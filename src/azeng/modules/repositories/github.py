"""Create GitHub repositories from locally generated project scaffolds."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from azeng.core.exceptions import AzengError

OWNER_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
REPOSITORY_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,100}$")


def authenticated_github_owners() -> tuple[str, ...]:
    """Return the authenticated GitHub user followed by their organizations."""
    check_github_authentication()
    username, _, _ = _github_identity()

    organizations_text = _run(
        ["gh", "api", "user/orgs", "--paginate", "--jq", ".[].login"],
        "list GitHub organizations",
    )
    organizations = [line.strip() for line in organizations_text.splitlines() if line.strip()]
    return tuple(dict.fromkeys([username, *organizations]))


def check_github_authentication() -> None:
    """Fail early unless GitHub CLI is installed and authenticated."""
    _require_executable("gh")
    _run(["gh", "auth", "status"], "check GitHub CLI authentication")


def create_github_repository(
    project_directory: Path,
    repository_name: str,
    owner: str,
    visibility: str,
) -> str:
    """Initialize, push, and protect a generated repository's main branch."""
    if OWNER_PATTERN.fullmatch(owner) is None:
        raise AzengError("GitHub owner must be a valid username or organization name.")
    if REPOSITORY_NAME_PATTERN.fullmatch(repository_name) is None:
        raise AzengError("Repository name contains unsupported characters.")
    if visibility not in {"private", "public"}:
        raise AzengError("Repository visibility must be 'private' or 'public'.")

    _require_executable("git")
    _require_executable("gh")
    check_github_authentication()
    username, account_id, display_name = _github_identity()
    project_directory = project_directory.resolve()
    repository = f"{owner}/{repository_name}"
    repository_url = f"https://github.com/{repository}"

    _run(["git", "-C", str(project_directory), "init", "--initial-branch=main"], "initialize git")
    _run(
        ["git", "-C", str(project_directory), "config", "user.name", display_name or username],
        "configure the initial commit author",
    )
    _run(
        [
            "git",
            "-C",
            str(project_directory),
            "config",
            "user.email",
            f"{account_id}+{username}@users.noreply.github.com",
        ],
        "configure the initial commit author",
    )
    _run(["git", "-C", str(project_directory), "add", "--all"], "stage scaffold files")
    _run(
        [
            "git",
            "-C",
            str(project_directory),
            "commit",
            "-m",
            "chore: initialize infrastructure repository",
        ],
        "create the initial commit",
    )

    try:
        _run(
            [
                "gh",
                "repo",
                "create",
                repository,
                f"--{visibility}",
                "--source",
                str(project_directory),
                "--remote",
                "origin",
                "--push",
            ],
            "create and push the GitHub repository",
        )
    except AzengError as exc:
        raise AzengError(
            f"Local scaffold and initial commit are ready at {project_directory}, "
            f"but GitHub repository '{repository}' could not be created: {exc}"
        ) from exc

    try:
        _run(
            ["gh", "repo", "edit", repository, "--default-branch", "main"],
            "set main as the default branch",
        )
        _run(
            [
                "gh",
                "api",
                "--method",
                "PUT",
                f"repos/{repository}/branches/main/protection",
                "--input",
                "-",
            ],
            "protect the main branch",
            input_text=json.dumps(_main_branch_protection()),
        )
    except AzengError as exc:
        raise AzengError(
            f"Repository {repository_url} was created and pushed, but GitHub could not "
            "set up the default branch and protection rule. Check your GitHub permissions "
            f"and plan, then configure 'main' manually. GitHub reported: {exc}"
        ) from exc

    return repository_url


def _main_branch_protection() -> dict[str, object]:
    return {
        "required_status_checks": None,
        "enforce_admins": True,
        "required_pull_request_reviews": {
            "required_approving_review_count": 0,
            "dismiss_stale_reviews": True,
        },
        "restrictions": None,
        "required_linear_history": True,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "required_conversation_resolution": True,
    }


def _github_identity() -> tuple[str, int, str | None]:
    identity_text = _run(
        ["gh", "api", "user", "--jq", "{login: .login, id: .id, name: .name}"],
        "read the authenticated GitHub account",
    )
    try:
        identity = json.loads(identity_text)
        username = identity["login"]
        account_id = identity["id"]
        display_name = identity["name"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise AzengError("GitHub CLI returned an invalid authenticated account response.") from exc
    if (
        not isinstance(username, str)
        or not username
        or not isinstance(account_id, int)
        or (display_name is not None and not isinstance(display_name, str))
    ):
        raise AzengError("GitHub CLI returned an invalid authenticated account response.")
    return username, account_id, display_name


def _require_executable(name: str) -> None:
    if shutil.which(name) is None:
        if name == "gh":
            raise AzengError(
                "GitHub CLI ('gh') is required. Install it from https://cli.github.com/ "
                "and authenticate with 'gh auth login'."
            )
        raise AzengError("Git is required to create and push the repository.")


def _run(
    command: list[str],
    action: str,
    *,
    input_text: str | None = None,
) -> str:
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            input=input_text,
            timeout=120,
        )
    except FileNotFoundError as exc:
        raise AzengError(f"Could not {action}: required executable was not found.") from exc
    except subprocess.TimeoutExpired as exc:
        raise AzengError(f"Timed out trying to {action}.") from exc
    except OSError as exc:
        raise AzengError(f"Could not {action}: {exc}") from exc

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip() or "no details provided"
        raise AzengError(f"Could not {action}: {details}")
    return result.stdout.strip()
