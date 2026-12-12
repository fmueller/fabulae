# Contributing to Fabulae

## Run a checkout

Install [mise](https://mise.jdx.dev/getting-started.html) and activate it in your shell. Review `mise.toml`, then run these commands from the repository root:

```sh
mise trust mise.toml
mise run setup
uv run --locked fabulae --help
uv run --locked pytest tests/unit/main_test.py
```

`mise.lock` pins uv, Taskrail and Lefthook. uv reads `.python-version` and syncs the development environment from `uv.lock`. No model or API key is needed. Without shell activation, prefix commands with `mise exec --`, including `git commit` and `git push` so the hooks can find the tools.

Setup points this repository's `core.hooksPath` at its own Git hooks directory and installs [Lefthook](lefthook.yml). The global Git configuration stays unchanged. Before committing, check `git var GIT_AUTHOR_IDENT` and set your local Git name and email if necessary. The hooks reject agent identities and automated attribution trailers or session links.

Use an imperative Conventional Commit subject, such as `fix(build): keep both drafts when timestamps match (T-008)`. For tracked work, put the short task key at the end. Leave a blank line, then explain why the change is needed, wrapping the body at 72 characters. Before a push, Lefthook checks outgoing authors and attribution and runs the offline suite.

## Check a change

Run the same Bash scripts as Linux CI:

```sh
mise run check
mise run check:dist
```

The first command validates planning, syncs the locked environment and runs Ruff lint and format checks, strict mypy and pytest. To apply fixes, run `uv run --locked ruff check --fix` and `uv run --locked ruff format`. Tests block IP sockets on Unix. Windows allows loopback TCP for async event loops. Stub model calls instead of disabling isolation.

CI also runs `UV_PYTHON=3.10 uv run --locked pytest` and `UV_PYTHON=3.14 uv run --locked pytest`. Set `UV_PROJECT_ENVIRONMENT` to a separate directory per interpreter to avoid replacing your default virtual environment.

The second command builds a source distribution and wheel in `dist/`, checks the upload metadata without publishing and records checksums with `shasum`. It compares the [license inventory](docs/THIRD_PARTY_LICENSE_AUDIT.md) with `uv.lock` and checks both archives for the exact notices. Review upstream licenses and notices whenever a locked version changes.

The distribution check runs the installed CLI on Python 3.10 and checks a bundled story shape and all five project formats on the default interpreter. The isolated installs resolve public package dependencies independently of the development lockfile and require network access.

## Track work with Taskrail

```sh
taskrail validate
taskrail status
taskrail next
taskrail coverage
```

Read the [active spec](planning/STATE.md) and the selected task in [planning/tasks](planning/tasks). Coverage measures links to the active spec. Taskrail calls future-spec tasks orphans even when their anchors are valid. Check the [roadmap](ROADMAP.md) before starting one.

- For new work, use `taskrail spec show v0.1.0 --anchors` with the active version, then `taskrail task new --title "..." --area <anchor>`. Fill in the task's description, acceptance criteria and verification plan.
- Run `taskrail start <id>` before implementation. If blocked, record why with `taskrail block <id> --reason "..."`.
- After implementation, run `taskrail complete <id>` and record actual evidence with `taskrail verify <id> --result pass --summary "..."`. Use `--result fail` for a failed verification. Keep unresolved work visible.
- Inspect the diff and run `taskrail validate` after each transition. Commit specs, task definitions and `planning/STATE.md`. Keep generated reports in the ignored `planning/artifacts/` directory.

The repository includes [Taskrail's skills](.agents/skills) for Amp and Claude. To install them in a new Taskrail checkout, run `taskrail init --with-skills`.

## Prepare a release

1. Review the [release task](planning/tasks/T-002-release-review.md), [license checklist](docs/THIRD_PARTY_LICENSE_AUDIT.md) and release notes. Check `mise exec -- uv version --short` against the intended tag. Run `mise run check`, then `RELEASE_TAG=v0.1.0 mise run check:dist` with the intended tag.
2. Confirm that PyPI trusts `fmueller/fabulae`'s `publish.yml` and TestPyPI trusts `publish-test.yml`. Neither workflow names a GitHub environment. A manual **Build** tests the selected revision and saves distributions. It neither verifies release eligibility nor publishes. **Publish to TestPyPI** is a separate manual upload.
3. Publishing a stable GitHub release triggers **Publish to PyPI**. The tag must match `v` plus the package version and point to the tip of `main`. Both publishers require the full Build workflow and verify the artifact checksums. Only the upload job receives an OIDC token permission.
