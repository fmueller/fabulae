# Working on Fabulae

- Follow [CONTRIBUTING.md](CONTRIBUTING.md) for `mise run setup`, Taskrail and release checks. Start tracked work with `taskrail validate`, `taskrail status` and the active spec in `planning/STATE.md`. Read the task's acceptance criteria before changing behavior.
- Create tasks with `taskrail task new`, passing `--dep` for each prerequisite. Use the CLI for status and verification. Edit spec prose and task descriptions directly. Never hand-edit managed state or mark a task verified on the strength of `taskrail validate`.
- Keep CLI wiring in `src/fabulae/main.py` and feature behavior in `src/fabulae/features/<slice>/`. Check [the architecture](docs/ARCHITECTURE.md) before changing shared model validation, history or generation pipelines.
- Treat existing story projects and `.fabulae/` history as user data. Use `tmp_path` for tests. Never run `--force` on an existing user project to make a check pass.
- Keep tests offline. Use the default fake LLM guard in `tests/conftest.py` or stub the agent. Strip ANSI escapes before matching rendered CLI text. Put `*_test.py` files under `tests/unit/` beside tests for the same feature.
- Run `mise run check` before handoff. For packaging, templates, story shapes, dependency or release changes also run `mise run check:dist`. Report any gate you could not run.
- Run `mise run setup` before the first commit. Use the maintainer's verified Git identity and follow the [Lefthook policy](CONTRIBUTING.md#run-a-checkout). Use imperative Conventional Commit subjects, a short task suffix such as `(T-007)` for tracked work, and a descriptive body wrapped at 72 characters. Do not add automated attribution or session links.
- Update `CHANGELOG.md` under Unreleased for user-facing changes. Keep versioned specs and the roadmap aligned when scope changes.
