"""Tests for the fabulae CLI."""

from pathlib import Path

import pytest

from fabulae import __version__
from fabulae.main import TEMPLATES_DIR, app
from fabulae.models import load_project
from tests.conftest import runner, strip_ansi


def test_version_command_shows_version() -> None:
    """Version command outputs the current version."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert f"fabulae v{__version__}" in result.output


def test_help_flag_shows_help() -> None:
    """The --help flag displays usage information."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Fabulae" in result.output
    assert "version" in result.output
    assert "narrative-patterns" not in result.output


def test_short_help_flag_shows_help() -> None:
    """The -h flag displays usage information."""
    result = runner.invoke(app, ["-h"])
    assert result.exit_code == 0
    assert "Fabulae" in result.output
    assert "version" in result.output
    assert "narrative-patterns" not in result.output


def test_no_command_shows_help() -> None:
    """Running without a command shows help."""
    result = runner.invoke(app)
    assert result.exit_code == 0
    assert "Fabulae" in result.output


@pytest.mark.parametrize(
    ("command", "agent_module"),
    [
        (["create", "new", "--idea", "A letter", "--no-shape", "--force"], "create.service"),
        (["build", "."], "build.scene_builder"),
        (["character", "suggest", "."], "entities.generation.character"),
    ],
)
def test_provider_settings_reach_agent(
    prose_project: Path, monkeypatch: pytest.MonkeyPatch, command: list[str], agent_module: str
) -> None:
    from unittest.mock import Mock

    from fabulae.llm import create_agent

    agent = Mock(wraps=create_agent)
    monkeypatch.setattr(f"fabulae.features.{agent_module}.create_agent", agent)
    monkeypatch.chdir(prose_project)
    monkeypatch.setenv("FABULAE_LLM_MODEL", "configured-model")
    monkeypatch.setenv("FABULAE_LLM_TEMPERATURE", "0.31")
    monkeypatch.setenv("FABULAE_LLM_SEED", "19")
    runner.invoke(app, command)
    config = agent.call_args.args[2]
    assert (config.model, config.temperature, config.seed) == ("configured-model", 0.31, 19)

    monkeypatch.setenv("FABULAE_LLM_SEED", "0")
    runner.invoke(app, [*command, "--model", "explicit-model", "--temperature", "0"])
    config = agent.call_args.args[2]
    assert (config.model, config.temperature, config.seed) == ("explicit-model", 0.0, 0)


def test_validate_command_succeeds(tmp_path: Path) -> None:
    """Validate command succeeds for a minimal project."""
    import yaml

    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "A test premise.",
                "scenes": [{"id": "scene-one", "location": "apiary"}],
            }
        )
    )
    (tmp_path / "world.yml").write_text(yaml.dump({"facts": [{"id": "apiary", "type": "location", "name": "Apiary"}]}))

    result = runner.invoke(app, ["validate", str(tmp_path)])
    assert result.exit_code == 0
    assert "Validation OK" in result.output


def test_validate_command_fails_for_missing_manifest(tmp_path: Path) -> None:
    """Validate command fails when fabulae.yml is missing."""
    result = runner.invoke(app, ["validate", str(tmp_path)])
    assert result.exit_code == 1
    assert "Validation failed" in result.output


@pytest.mark.parametrize(
    ("format_name", "extra_files"),
    [
        ("novel", {"characters.yml", "world.yml"}),
        ("novella", set()),
        ("short-story", {"characters.yml"}),
        ("micro-prose", set()),
        ("poem", set()),
    ],
)
def test_init_command_creates_project(tmp_path: Path, format_name: str, extra_files: set[str]) -> None:
    options = [] if format_name == "novel" else ["--format", format_name]
    result = runner.invoke(app, ["init", *options, str(tmp_path)])
    assert result.exit_code == 0
    assert f"format: {format_name}" in strip_ansi(result.output)
    assert load_project(tmp_path).plot.format == format_name
    expected_files = {"fabulae.yml", "plot.yml", "style.yml", ".gitignore"} | extra_files
    assert {path.name for path in tmp_path.iterdir() if path.is_file()} == expected_files
    assert (tmp_path / "fabulae.yml").read_bytes() == (TEMPLATES_DIR / format_name / "fabulae.yml").read_bytes()


def test_init_command_format_short_flag(tmp_path: Path) -> None:
    """Init command accepts -f as short flag for --format."""
    result = runner.invoke(app, ["init", "-f", "poem", str(tmp_path)])
    assert result.exit_code == 0
    assert "format: poem" in result.output


def test_init_command_fails_on_unknown_format(tmp_path: Path) -> None:
    """Init command fails for unknown format."""
    result = runner.invoke(app, ["init", "--format", "screenplay", str(tmp_path)])
    assert result.exit_code != 0
    assert "Unknown format" in result.output
    assert "screenplay" in result.output


def test_init_command_fails_on_existing_files(tmp_path: Path) -> None:
    """Init command fails when target files already exist."""
    (tmp_path / "fabulae.yml").write_text("version: 9.9.9", encoding="utf-8")

    result = runner.invoke(app, ["init", str(tmp_path)])
    assert result.exit_code == 1
    assert "already exist" in strip_ansi(result.output)
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == {"fabulae.yml": b"version: 9.9.9"}


def test_init_command_overwrites_with_force(tmp_path: Path) -> None:
    """Init command overwrites existing files when forced."""
    (tmp_path / "fabulae.yml").write_text("version: 9.9.9", encoding="utf-8")

    result = runner.invoke(app, ["init", "--force", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / "fabulae.yml").read_bytes() == (TEMPLATES_DIR / "novel" / "fabulae.yml").read_bytes()
