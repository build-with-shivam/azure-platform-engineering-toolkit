#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ -z "$1" ]; then
  echo "Usage: $0 <release-tag> [release-source-directory]" >&2
  exit 2
fi

release_tag="$1"
version="${release_tag#v}"
release_source="${2:-}"
work_dir="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/azeng-release-verify.XXXXXX")"
trap 'rm -rf "$work_dir"' EXIT

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "$release_source" ]; then
  release_source="$repo_root"
fi
if [ ! -d "$release_source" ]; then
  echo "Release source directory does not exist: $release_source" >&2
  exit 2
fi

venv_dir="$work_dir/venv"
generated_project="$work_dir/published-package-smoke"

python -m venv "$venv_dir"

for attempt in $(seq 1 20); do
  if "$venv_dir/bin/python" -m pip install \
    "azure-platform-engineering-toolkit[dev]==${version}"; then
    break
  fi
  if [ "$attempt" -eq 20 ]; then
    echo "::error::Published version ${version} is not installable from PyPI." >&2
    exit 1
  fi
  echo "PyPI may still be processing ${version}; retrying in 30 seconds (attempt ${attempt}/20)." >&2
  sleep 30
done

"$venv_dir/bin/python" -c \
  'import pathlib, sys, azeng; path = pathlib.Path(azeng.__file__).resolve(); prefix = pathlib.Path(sys.prefix).resolve(); print(f"Testing installed package: {path}"); assert prefix in path.parents, path'
test "$("$venv_dir/bin/azeng" version)" = "$version"
"$venv_dir/bin/azeng" golden-path list

cd "$release_source"
"$venv_dir/bin/python" -m pytest

"$venv_dir/bin/azeng" golden-path generate python-api \
  --name published-package-smoke --output "$work_dir"
cd "$generated_project"
"$venv_dir/bin/python" -m pip install -e ".[dev]"
"$venv_dir/bin/python" -m pytest
