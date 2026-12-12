#!/usr/bin/env bash
set -euo pipefail

version=$(uv version --short)
if [[ -n ${RELEASE_TAG:-} && $RELEASE_TAG != "v$version" ]]; then
    echo "Expected release tag v$version, got $RELEASE_TAG" >&2
    exit 1
fi

uv build --no-build-logs
wheel="dist/fabulae-$version-py3-none-any.whl"
sdist="dist/fabulae-$version.tar.gz"
uv run --locked python scripts/check-notices.py "$version"
shasum -a 256 "$wheel" "$sdist" > dist/SHA256SUMS
uv publish --dry-run --trusted-publishing never "$wheel" "$sdist"

# Exercise what a user installs, without the editable checkout or dev dependencies.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
uv venv "$tmp/venv"
uv pip install --python "$tmp/venv/bin/python" "$wheel"
root=$PWD
(
    cd "$tmp"
    unset PYTHONPATH
    uv run --isolated --no-project --python 3.10 --with "$root/$wheel" fabulae version | grep -Fx "fabulae v$version"
    venv/bin/fabulae version | grep -Fx "fabulae v$version"
    venv/bin/fabulae shapes heros-journey | grep -Fx 'ID: heros-journey'
    for format in novel novella short-story micro-prose poem; do
        venv/bin/fabulae init --format "$format" "$format"
        diff -r "$root/src/fabulae/data/templates/$format" "$format"
        venv/bin/fabulae validate "$format"
    done
)
shasum -a 256 --check dist/SHA256SUMS
