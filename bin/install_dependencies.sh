#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="${1:-$(pwd)}"
cd "$PROJECT_ROOT"

if [[ ! -f pyproject.toml ]]; then
  echo 'ERROR: pyproject.toml not found in project root' >&2
  exit 1
fi

if ! command -v poetry >/dev/null 2>&1; then
  echo 'Installing Poetry...'
  curl -sSL https://install.python-poetry.org | python -
  export PATH="$HOME/.local/bin:$PATH"
fi

# Install into the active Python environment (Conda in Docker, Colab runtime in Colab).
export POETRY_VIRTUALENVS_CREATE=false
poetry install --no-interaction --no-ansi --no-root
