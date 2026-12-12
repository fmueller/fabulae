#!/usr/bin/env bash
set -euo pipefail

taskrail validate
bash scripts/check-author-test.sh
bash scripts/check-commit-msg-test.sh
bash scripts/check-push-messages-test.sh
uv sync --locked --dev
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked mypy
uv run --locked pytest
