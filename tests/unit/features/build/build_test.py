"""Tests for build command."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
import yaml
from pydantic import BaseModel, ValidationError
from typer.testing import CliRunner

from fabulae.features.build import schemas
from fabulae.features.build.schemas import (
    BuildMetadata,
    BuildOptions,
    BuildOutput,
    ChapterOutput,
    FragmentOutput,
    SceneHook,
    SceneOutput,
)
from fabulae.features.build.writer import write_build_output
from fabulae.history.manager import HistoryManager
from fabulae.llm import FakeAgent
from fabulae.main import app

runner = CliRunner()


def strip_ansi(text: str) -> str:
    """Strip ANSI escape codes from text."""
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def create_novel_project(tmp_path: Path) -> Path:
    """Create a minimal novel project for testing."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0", "title": "Test Novel"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "A test story about adventure.",
                "format": "novel",
                "title": "Test Novel",
                "chapters": [
                    {"id": "chapter-01", "title": "Beginning", "scene_ids": ["scene-01"]},
                    {"id": "chapter-02", "title": "Middle", "scene_ids": ["scene-02"]},
                ],
                "scenes": [
                    {
                        "id": "scene-01",
                        "summary": "First scene",
                        "characters": ["char-01"],
                        "beats": [{"id": "beat-01", "kind": "opening"}],
                    },
                    {
                        "id": "scene-02",
                        "summary": "Second scene",
                        "characters": ["char-01"],
                        "beats": [{"id": "beat-02", "kind": "development"}],
                    },
                ],
            }
        )
    )
    (tmp_path / "characters.yml").write_text(
        yaml.dump(
            {
                "characters": [
                    {"id": "char-01", "name": "Alice", "role": "protagonist"},
                ]
            }
        )
    )
    (tmp_path / "style.yml").write_text(
        yaml.dump(
            {
                "language": "en",
                "pov": "third-person limited",
                "tense": "past",
            }
        )
    )
    return tmp_path


def create_short_story_project(tmp_path: Path) -> Path:
    """Create a minimal short-story project for testing."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "A brief tale.",
                "format": "short-story",
                "scenes": [
                    {"id": "scene-01", "summary": "Only scene"},
                ],
            }
        )
    )
    return tmp_path


def create_micro_prose_project(tmp_path: Path) -> Path:
    """Create a minimal micro-prose project for testing."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "Flash fiction.",
                "format": "micro-prose",
                "fragments": [
                    {"id": "frag-01", "content": "Opening moment."},
                    {"id": "frag-02", "content": "Closing moment."},
                ],
            }
        )
    )
    return tmp_path


def create_poem_project(tmp_path: Path) -> Path:
    """Create a minimal poem project for testing."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "Nature's beauty.",
                "format": "poem",
                "poem_form": "free verse",
                "stanzas": [
                    {"id": "stanza-01", "lines": ["First line seed"]},
                    {"id": "stanza-02", "lines": ["Second line seed"]},
                ],
            }
        )
    )
    return tmp_path


def create_poem_lines_project(tmp_path: Path) -> Path:
    """Create a poem project with only lines (no stanzas)."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "Haiku about snow.",
                "format": "poem",
                "poem_form": "haiku",
                "lines": ["Snow falls softly", "Winter silence"],
            }
        )
    )
    return tmp_path


def create_novella_project_without_chapters(tmp_path: Path) -> Path:
    """Create a novella project with scenes but no chapters."""
    (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
    (tmp_path / "plot.yml").write_text(
        yaml.dump(
            {
                "premise": "A botanist returns to confront the family land sale.",
                "format": "novella",
                "scenes": [
                    {
                        "id": "scene-01",
                        "summary": "June walks the orchard rows.",
                    },
                    {
                        "id": "scene-02",
                        "summary": "June confronts her uncle.",
                    },
                ],
            }
        )
    )
    return tmp_path


class TestBuildCommand:
    """Tests for build CLI command."""

    def test_colliding_builds_keep_both_drafts_and_record_their_paths(self, tmp_path: Path) -> None:
        create_short_story_project(tmp_path)
        output = tmp_path / "drafts"
        summary = SimpleNamespace(output=schemas.ContinuitySummary(summary="A decision."))
        with patch("fabulae.features.build.cli.datetime") as clock, patch.object(FakeAgent, "run") as run:
            clock.now.return_value = datetime(2026, 1, 2, 3, 4, 5)
            for prose in ("She left.", "She stayed."):
                scene = schemas.EnhancedSceneProseOutput(
                    title="The choice", beats=[schemas.BeatProseOutput(beat_id="beat-01", prose=prose, word_count=2)]
                )
                run.side_effect = [SimpleNamespace(output=scene), summary]
                result = runner.invoke(app, ["build", str(tmp_path), "--output", str(output), "--seed", "42"])
                assert result.exit_code == 0, result.output

        paths = {Path(entry.parameters["output_dir"]) for entry in HistoryManager(tmp_path).get_history()}
        assert output / "2026-01-02_030405_seed42" in paths
        assert {(path / "story.md").read_text() for path in paths} == {"She left.", "She stayed."}

    def test_empty_enhanced_scene_fails_without_writing_a_draft(self, tmp_path: Path) -> None:
        create_short_story_project(tmp_path)

        async def run(agent: FakeAgent[BaseModel], prompt: str) -> SimpleNamespace:
            data = {"title": "The choice", "beats": [], "summary": "A decision."}
            return SimpleNamespace(output=agent.output_type.model_validate(data))

        with patch.object(FakeAgent, "run", run):
            result = runner.invoke(app, ["build", str(tmp_path)])

        assert result.exit_code == 1
        assert "Build failed" in strip_ansi(result.output)
        assert not (tmp_path / "output").exists()
        assert HistoryManager(tmp_path).get_history()[0].result == "failed"

    @pytest.mark.parametrize("format_name", ["novel", "poem"])
    def test_build_rejects_blank_rendered_text(self, tmp_path: Path, format_name: str) -> None:
        if format_name == "novel":
            create_novel_project(tmp_path)
        else:
            create_poem_lines_project(tmp_path)

        async def run(agent: FakeAgent[BaseModel], prompt: str) -> SimpleNamespace:
            data = {
                "title": "Only a title",
                "beats": [{"beat_id": "beat-01", "prose": "# ", "word_count": 0}],
                "summary": "A decision.",
                "content": "# ",
            }
            return SimpleNamespace(output=agent.output_type.model_validate(data))

        with patch.object(FakeAgent, "run", run):
            result = runner.invoke(app, ["build", str(tmp_path), "--format", "txt"])

        assert result.exit_code == 1, result.output
        assert "rendered narrative is empty" in strip_ansi(result.output)
        assert not list((tmp_path / "output").glob("*/*"))
        assert HistoryManager(tmp_path).get_history()[0].result == "failed"

    def test_build_help_shows_options(self) -> None:
        """Build command help shows all options."""
        result = runner.invoke(app, ["build", "--help"])
        assert result.exit_code == 0
        output = strip_ansi(result.output)
        assert "--output" in output
        assert "--seed" in output
        assert "--model" in output
        assert "--temperature" in output
        assert "--format" in output

    def test_build_invalid_project_path_fails(self, tmp_path: Path) -> None:
        """Building with invalid project path fails."""
        result = runner.invoke(app, ["build", str(tmp_path / "nonexistent")])
        assert result.exit_code == 1
        assert "Failed to load project" in result.output or "not found" in result.output.lower()

    def test_build_malformed_yaml_shows_clean_error(self, tmp_path: Path) -> None:
        """Building with malformed YAML shows a clean error, not a traceback."""
        (tmp_path / "fabulae.yml").write_text("version: 0.1.0\n")
        (tmp_path / "plot.yml").write_text("{{{broken\n")

        result = runner.invoke(app, ["build", str(tmp_path)])
        output = strip_ansi(result.output)
        assert result.exit_code == 1
        assert "Failed to load project" in output
        assert "Traceback" not in output

    def test_build_invalid_format_project_fails(self, tmp_path: Path) -> None:
        """Building with invalid format project fails."""
        (tmp_path / "fabulae.yml").write_text(yaml.dump({"version": "0.1.0"}))
        (tmp_path / "plot.yml").write_text(
            yaml.dump(
                {
                    "premise": "Test",
                    "format": "novel",
                    # Missing required scenes
                }
            )
        )

        result = runner.invoke(app, ["build", str(tmp_path)])
        assert result.exit_code == 1


class TestBuildSchemas:
    """Tests for build output schemas."""

    @pytest.mark.parametrize(
        ("schema", "data"),
        [
            (schemas.EnhancedSceneProseOutput, {"title": "Only a title"}),
            (schemas.BeatProseOutput, {"beat_id": "beat-01", "prose": " \n", "word_count": 1}),
            (schemas.SceneProseOutput, {"title": "Only a title", "content": "\t"}),
            (schemas.FragmentProseOutput, {"content": ""}),
            (schemas.EnhancedFragmentProseOutput, {"content": " "}),
            (schemas.StanzaProseOutput, {"lines": []}),
            (schemas.EnhancedStanzaProseOutput, {"lines": [" ", "\n"]}),
            (schemas.PoemProseOutput, {"content": "\n\n"}),
        ],
    )
    def test_rejects_empty_model_prose(self, schema: type[BaseModel], data: dict[str, object]) -> None:
        with pytest.raises(ValidationError):
            schema.model_validate(data)

    def test_build_metadata_serialization(self) -> None:
        """BuildMetadata serializes correctly."""
        metadata = BuildMetadata(
            project_name="Test",
            format="novel",
            seed=42,
            model="test-model",
            temperature=0.7,
            timestamp=datetime(2024, 1, 15, 14, 30, 52),
            version="0.1.0",
        )
        json_str = metadata.model_dump_json()
        assert "Test" in json_str
        assert "42" in json_str

    def test_scene_output_validation(self) -> None:
        """SceneOutput validates word count."""
        scene = SceneOutput(
            scene_id="scene-01",
            content="Hello world",
            word_count=2,
        )
        assert scene.word_count == 2

    def test_build_output_with_chapters(self) -> None:
        """BuildOutput accepts chapters."""
        output = BuildOutput(
            metadata=BuildMetadata(
                project_name="Test",
                format="novel",
                model="test",
                temperature=0.7,
                timestamp=datetime.now(),
                version="0.1.0",
            ),
            chapters=[
                ChapterOutput(
                    chapter_id="ch-01",
                    title="First",
                    scenes=[
                        SceneOutput(scene_id="s-01", content="Test", word_count=1),
                    ],
                    word_count=1,
                )
            ],
            full_text="# First\n\nTest",
            total_word_count=1,
        )
        assert output.chapters is not None and len(output.chapters) == 1


class TestBuildWriter:
    """Tests for build output writer."""

    def _create_metadata(self) -> BuildMetadata:
        return BuildMetadata(
            project_name="Test Story",
            format="novel",
            seed=42,
            model="test-model",
            temperature=0.7,
            timestamp=datetime(2024, 1, 15, 14, 30, 52),
            version="0.1.0",
        )

    def test_title_alone_is_not_a_draft(self, tmp_path: Path) -> None:
        output = BuildOutput(metadata=self._create_metadata(), full_text=" \n", total_word_count=0)
        with pytest.raises(ValueError, match="rendered narrative is empty"):
            write_build_output(output, tmp_path)
        assert not list(tmp_path.iterdir())

    def test_write_build_output_creates_files(self, tmp_path: Path) -> None:
        """Writer creates expected output files."""
        output = BuildOutput(
            metadata=self._create_metadata(),
            full_text="# Test\n\nHello world.",
            total_word_count=2,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "md")

        assert (output_dir / "build.json").exists()
        assert (output_dir / "story.md").exists()

        story_content = (output_dir / "story.md").read_text()
        assert story_content.startswith("# Test Story\n\n")

    def test_write_build_output_txt_format(self, tmp_path: Path) -> None:
        """Writer strips markdown for txt format."""
        output = BuildOutput(
            metadata=self._create_metadata(),
            full_text="# Heading\n\n**Bold** text.",
            total_word_count=3,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "txt")

        txt_content = (output_dir / "story.txt").read_text()
        assert "# Heading" not in txt_content
        assert "**Bold**" not in txt_content
        assert "Bold text" in txt_content
        assert txt_content.startswith("Test Story")

    def test_write_build_output_html_format(self, tmp_path: Path) -> None:
        """Writer converts to HTML correctly."""
        output = BuildOutput(
            metadata=self._create_metadata(),
            full_text="# Heading\n\nParagraph text.",
            total_word_count=3,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "html")

        html_content = (output_dir / "story.html").read_text()
        assert "<h1>Test Story</h1>" in html_content
        assert "<h1>Heading</h1>" in html_content
        assert "<p>Paragraph text.</p>" in html_content
        assert "<!DOCTYPE html>" in html_content

    def test_write_build_output_with_chapters(self, tmp_path: Path) -> None:
        """Writer creates chapter files when chapters present."""
        output = BuildOutput(
            metadata=self._create_metadata(),
            chapters=[
                ChapterOutput(
                    chapter_id="ch-01",
                    title="First Chapter",
                    scenes=[
                        SceneOutput(scene_id="s-01", content="Scene content.", word_count=2),
                    ],
                    word_count=2,
                ),
            ],
            full_text="# First Chapter\n\nScene content.",
            total_word_count=2,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "md")

        chapters_dir = output_dir / "chapters"
        assert chapters_dir.exists()
        chapter_files = list(chapters_dir.glob("*.md"))
        assert len(chapter_files) == 1
        assert "first-chapter" in chapter_files[0].name

    def test_write_build_output_with_fragments(self, tmp_path: Path) -> None:
        """Writer creates fragment files when fragments present."""
        output = BuildOutput(
            metadata=BuildMetadata(
                project_name="Test",
                format="micro-prose",
                model="test",
                temperature=0.7,
                timestamp=datetime.now(),
                version="0.1.0",
            ),
            fragments=[
                FragmentOutput(fragment_id="frag-01", content="First fragment.", word_count=2),
                FragmentOutput(fragment_id="frag-02", content="Second fragment.", word_count=2),
            ],
            full_text="First fragment.\n\n---\n\nSecond fragment.",
            total_word_count=4,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "md")

        fragments_dir = output_dir / "fragments"
        assert fragments_dir.exists()
        fragment_files = list(fragments_dir.glob("*.md"))
        assert len(fragment_files) == 2

    def test_write_build_output_no_title_header_for_untitled(self, tmp_path: Path) -> None:
        """Writer does not add title header when project is 'Untitled'."""
        metadata = BuildMetadata(
            project_name="Untitled",
            format="novel",
            seed=None,
            model="test-model",
            temperature=0.7,
            timestamp=datetime(2024, 1, 15, 14, 30, 52),
            version="0.1.0",
        )
        output = BuildOutput(
            metadata=metadata,
            full_text="Some content.",
            total_word_count=2,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "md")

        story_content = (output_dir / "story.md").read_text()
        assert story_content == "Some content."

    def test_write_build_metadata_json(self, tmp_path: Path) -> None:
        """Writer saves metadata as JSON."""
        output = BuildOutput(
            metadata=self._create_metadata(),
            full_text="Test",
            total_word_count=1,
        )
        output_dir = tmp_path / "output"

        write_build_output(output, output_dir, "md")

        import json

        metadata = json.loads((output_dir / "build.json").read_text())
        assert metadata["project_name"] == "Test Story"
        assert metadata["seed"] == 42
        assert metadata["model"] == "test-model"


class TestBuildPrompts:
    """Tests for build prompts."""

    def test_scene_prompt_includes_premise(self) -> None:
        """Scene prompt includes story premise."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A story about testing.",
        )

        assert "A story about testing" in prompt
        assert "scene-01" in prompt

    def test_fragment_prompt_includes_context(self) -> None:
        """Fragment prompt includes prior fragments."""
        from fabulae.features.build.prompts import build_fragment_prompt
        from fabulae.models import Fragment

        fragment = Fragment(id="frag-01", content="Test fragment.")

        prompt = build_fragment_prompt(
            fragment=fragment,
            style=None,
            prior_fragments=["Previous fragment content."],
            premise="Flash fiction.",
        )

        assert "Previous fragment content" in prompt
        assert "Flash fiction" in prompt

    def test_stanza_prompt_includes_form(self) -> None:
        """Stanza prompt includes poem form."""
        from fabulae.features.build.prompts import build_stanza_prompt
        from fabulae.models import Stanza

        stanza = Stanza(id="stanza-01", lines=["Line seed"])

        prompt = build_stanza_prompt(
            stanza=stanza,
            style=None,
            prior_stanzas=[],
            premise="Nature poem.",
            poem_form="sonnet",
            poem_meter="iambic pentameter",
            poem_rhyme_scheme="ABAB",
        )

        assert "sonnet" in prompt
        assert "iambic pentameter" in prompt
        assert "ABAB" in prompt

    def test_scene_system_prompt_includes_dialogue_guidelines(self) -> None:
        """Standard scene system prompt includes dialogue craft guidelines."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)

        assert "dialogue" in prompt.lower()
        assert "new paragraph" in prompt.lower()
        assert "attribution" in prompt.lower()

    def test_scene_prompt_includes_character_desire_need_flaw(self) -> None:
        """Standard scene prompt includes character desire/need/flaw (detailed=True)."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Character, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            characters=["char-01"],
            beats=[Beat(id="beat-01", kind="opening")],
        )
        characters = [
            Character(
                id="char-01",
                name="Alice",
                role="protagonist",
                desire="Find the truth",
                need="Accept herself",
                flaw="Stubbornness",
            )
        ]

        prompt = build_scene_prompt(
            scene=scene,
            characters=characters,
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "Desire: Find the truth" in prompt
        assert "Need: Accept herself" in prompt
        assert "Flaw: Stubbornness" in prompt

    def test_scene_prompt_includes_dialogue_instructions(self) -> None:
        """Standard scene user prompt includes dialogue instructions."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "dialogue" in prompt.lower()
        assert "new paragraph" in prompt.lower()

    def test_enhanced_scene_system_prompt_includes_dialogue_guidelines(self) -> None:
        """Enhanced scene system prompt includes dialogue craft guidelines."""
        from fabulae.features.build.prompts import build_enhanced_scene_system_prompt

        prompt = build_enhanced_scene_system_prompt(style=None)

        assert "dialogue" in prompt.lower()
        assert "new paragraph" in prompt.lower()
        assert "attribution" in prompt.lower()
        assert "desire" in prompt.lower()

    def test_enhanced_scene_prompt_includes_dialogue_instructions(self) -> None:
        """Enhanced scene user prompt includes dialogue formatting in beat instructions."""
        from fabulae.features.build.prompts import build_enhanced_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_enhanced_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "new paragraph" in prompt.lower()
        assert "attribution" in prompt.lower()

    def test_scene_prompt_includes_word_count_target_for_novel(self) -> None:
        """Scene prompt includes a word count target section for novel format."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[
                Beat(id="beat-01", kind="opening"),
                Beat(id="beat-02", kind="development"),
            ],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
            fmt="novel",
        )

        assert "Word Count Target" in prompt
        # 2 beats × 400 default = 800
        assert "800 words" in prompt

    def test_scene_prompt_word_count_uses_explicit_beat_targets(self) -> None:
        """Scene prompt sums explicit beat target_words when provided."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[
                Beat(id="beat-01", kind="opening", target_words=200),
                Beat(id="beat-02", kind="climax", target_words=500),
            ],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
            fmt="novel",
        )

        assert "Word Count Target" in prompt
        assert "700 words" in prompt

    def test_scene_prompt_word_count_mixes_explicit_and_default(self) -> None:
        """Scene prompt mixes explicit beat targets with format defaults."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[
                Beat(id="beat-01", kind="opening", target_words=100),
                Beat(id="beat-02", kind="development"),  # will use short-story default: 150
            ],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
            fmt="short-story",
        )

        assert "Word Count Target" in prompt
        assert "250 words" in prompt

    def test_scene_prompt_no_word_count_without_fmt(self) -> None:
        """Scene prompt uses novel default when fmt is None (backward compat)."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        # Falls back to novel default (400 per beat)
        assert "Word Count Target" in prompt
        assert "400 words" in prompt

    def test_scene_prompt_beat_shows_default_target_words(self) -> None:
        """Beat without explicit target_words shows format default in beat listing."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
            fmt="short-story",
        )

        assert "Target words: ~150" in prompt

    def test_enhanced_scene_prompt_includes_word_count_target(self) -> None:
        """Enhanced scene prompt includes word count target section."""
        from fabulae.features.build.prompts import build_enhanced_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[
                Beat(id="beat-01", kind="opening"),
                Beat(id="beat-02", kind="climax"),
                Beat(id="beat-03", kind="resolution"),
            ],
        )

        prompt = build_enhanced_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
            fmt="novella",
        )

        assert "Word Count Target" in prompt
        # 3 beats × 250 default = 750
        assert "750 words" in prompt

    def test_scene_system_prompt_mentions_word_count(self) -> None:
        """Standard system prompt mentions word-count targets."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)
        assert "word-count" in prompt.lower()

    def test_enhanced_scene_system_prompt_mentions_word_count(self) -> None:
        """Enhanced system prompt mentions word-count targets."""
        from fabulae.features.build.prompts import build_enhanced_scene_system_prompt

        prompt = build_enhanced_scene_system_prompt(style=None)
        assert "word-count" in prompt.lower()

    def test_compute_scene_word_target_no_beats(self) -> None:
        """_compute_scene_word_target returns None for empty beats."""
        from fabulae.features.build.prompts import _compute_scene_word_target

        assert _compute_scene_word_target([], "novel") is None

    def test_compute_scene_word_target_poem_returns_none(self) -> None:
        """_compute_scene_word_target returns None for poem format."""
        from fabulae.features.build.prompts import _compute_scene_word_target
        from fabulae.models import Beat

        beats = [Beat(id="beat-01", kind="opening")]
        assert _compute_scene_word_target(beats, "poem") is None

    def test_default_beat_words_per_format(self) -> None:
        """DEFAULT_BEAT_WORDS has reasonable values for all prose formats."""
        from fabulae.features.build.prompts import DEFAULT_BEAT_WORDS

        assert DEFAULT_BEAT_WORDS["novel"] > DEFAULT_BEAT_WORDS["novella"]
        assert DEFAULT_BEAT_WORDS["novella"] > DEFAULT_BEAT_WORDS["short-story"]
        assert DEFAULT_BEAT_WORDS["short-story"] > 0


class TestBuildService:
    """Tests for build service orchestration."""

    def test_build_project_chaptered_format(self, tmp_path: Path) -> None:
        """Build service handles chaptered formats."""
        import asyncio

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_novel_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        # Mock the agent to return test content
        mock_result = AsyncMock()
        mock_result.output = SceneProseOutput(title="Test Title", content="Generated scene content.")

        summary_mock = AsyncMock()
        summary_mock.output = type(
            "Summary", (), {"summary": "Scene summary.", "open_threads": [], "emotional_states": []}
        )()

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(side_effect=[mock_result, summary_mock] * 10)
            mock_create.return_value = mock_agent

            # Use non-enhanced mode for simpler mocking
            options = BuildOptions(enhanced=False)
            result = asyncio.run(build_project(project, config, seed=42, options=options))

        assert result.chapters is not None
        assert len(result.chapters) == 2
        assert result.total_word_count > 0

    def test_build_project_micro_prose_format(self, tmp_path: Path) -> None:
        """Build service handles micro-prose format."""
        import asyncio

        from fabulae.features.build.schemas import FragmentProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_micro_prose_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = FragmentProseOutput(content="Generated fragment content.")

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(return_value=mock_result)
            mock_create.return_value = mock_agent

            # Use non-enhanced mode for simpler mocking
            options = BuildOptions(enhanced=False)
            result = asyncio.run(build_project(project, config, options=options))

        assert result.fragments is not None
        assert len(result.fragments) == 2

    def test_build_project_poem_format(self, tmp_path: Path) -> None:
        """Build service handles poem format with stanzas."""
        import asyncio

        from fabulae.features.build.schemas import StanzaProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_poem_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = StanzaProseOutput(lines=["Line one", "Line two"])

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(return_value=mock_result)
            mock_create.return_value = mock_agent

            # Use non-enhanced mode for simpler mocking
            options = BuildOptions(enhanced=False)
            result = asyncio.run(build_project(project, config, options=options))

        assert result.stanzas is not None
        assert len(result.stanzas) == 2

    def test_build_project_poem_lines_format(self, tmp_path: Path) -> None:
        """Build service handles poem format with only lines."""
        import asyncio

        from fabulae.features.build.schemas import PoemProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_poem_lines_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = PoemProseOutput(content="Complete poem text\nLine two")

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(return_value=mock_result)
            mock_create.return_value = mock_agent

            result = asyncio.run(build_project(project, config))

        assert result.poem is not None
        assert "Complete poem text" in result.poem

    def test_build_project_with_seed(self, tmp_path: Path) -> None:
        """Build service uses seed for reproducibility."""
        import asyncio

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_short_story_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = SceneProseOutput(title="Test Title", content="Content.")

        summary_mock = AsyncMock()
        summary_mock.output = type("Summary", (), {"summary": "Summary.", "open_threads": [], "emotional_states": []})()

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(side_effect=[mock_result, summary_mock])
            mock_create.return_value = mock_agent

            # Run with seed (use non-enhanced mode for simpler mocking)
            options = BuildOptions(enhanced=False)
            result = asyncio.run(build_project(project, config, seed=12345, options=options))

        assert result.metadata.seed == 12345

    def test_build_project_chaptered_without_chapters_falls_back(self, tmp_path: Path) -> None:
        """Chaptered format without chapters falls back to scene-based build."""
        import asyncio

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_novella_project_without_chapters(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = SceneProseOutput(title="Test Title", content="Generated scene content.")

        summary_mock = AsyncMock()
        summary_mock.output = type(
            "Summary", (), {"summary": "Scene summary.", "open_threads": [], "emotional_states": []}
        )()

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(side_effect=[mock_result, summary_mock] * 10)
            mock_create.return_value = mock_agent

            # Use non-enhanced mode for simpler mocking
            options = BuildOptions(enhanced=False)
            result = asyncio.run(build_project(project, config, options=options))

        assert result.scenes is not None
        assert len(result.scenes) == 2
        assert result.chapters is None
        assert result.total_word_count > 0
        assert "Generated scene content" in result.full_text

    def test_build_project_chaptered_without_chapters_warns(self, tmp_path: Path) -> None:
        """Chaptered format without chapters issues a warning via progress."""
        import asyncio
        from unittest.mock import MagicMock

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_novella_project_without_chapters(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        mock_result = AsyncMock()
        mock_result.output = SceneProseOutput(title="Test Title", content="Content.")

        summary_mock = AsyncMock()
        summary_mock.output = type("Summary", (), {"summary": "Summary.", "open_threads": [], "emotional_states": []})()

        progress = MagicMock()

        with patch("fabulae.features.build.scene_builder.create_agent") as mock_create:
            mock_agent = AsyncMock()
            mock_agent.run = AsyncMock(side_effect=[mock_result, summary_mock] * 10)
            mock_create.return_value = mock_agent

            # Use non-enhanced mode for simpler mocking
            options = BuildOptions(enhanced=False)
            asyncio.run(build_project(project, config, progress=progress, options=options))

        progress.warn.assert_called_once()
        assert "No chapters found" in progress.warn.call_args[0][0]

    def test_build_project_unknown_format_raises(self, tmp_path: Path) -> None:
        """Build service raises for unknown format."""
        import asyncio

        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import Plot, Project, ProjectConfig

        project = Project(
            config=ProjectConfig(version="0.1.0"),
            plot=Plot(
                premise="Test",
                format="novel",  # Will be overwritten
                scenes=[],
            ),
        )
        # Hack to set invalid format
        object.__setattr__(project.plot, "format", "unknown-format")
        config = LLMConfig(model="test")

        with pytest.raises(ValueError, match="Unknown format"):
            asyncio.run(build_project(project, config))


class TestBuildLanguageGuard:
    """Tests for language enforcement in build."""

    def test_build_help_shows_language_option(self) -> None:
        """Build command help shows --language option."""
        result = runner.invoke(app, ["build", "--help"])
        assert result.exit_code == 0
        output = strip_ansi(result.output)
        assert "--language" in output

    def test_build_language_flag_accepted(self, tmp_path: Path) -> None:
        """Build command accepts --language flag."""
        import asyncio

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_short_story_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        # Patch guards to skip detection (test just ensures no crash)
        with patch("fabulae.features.build.scene_builder.run_with_guards") as mock_guard:
            mock_guard.return_value = (
                SceneProseOutput(title="Test Title", content="Inhalt auf Deutsch."),
                type("Result", (), {"passed": True, "skipped": True})(),
            )
            # Also mock generate_continuity_summary since it's called after scene building
            with patch(
                "fabulae.features.build.pipelines.sequential.generate_continuity_summary",
                new_callable=AsyncMock,
                return_value="Summary of the scene.",
            ):
                # Use non-enhanced mode for simpler mocking
                options = BuildOptions(enhanced=False)
                result = asyncio.run(build_project(project, config, expected_language="de", options=options))

        assert result.scenes is not None

    def test_build_uses_style_language_when_no_flag(self, tmp_path: Path) -> None:
        """Build resolves language from style.yml when no --language flag."""
        import asyncio

        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.features.build.service import build_project
        from fabulae.llm import LLMConfig
        from fabulae.models import load_project

        create_novel_project(tmp_path)
        project = load_project(tmp_path)
        config = LLMConfig(model="test")

        # project has style.language = "en" from create_novel_project
        assert project.style is not None
        assert project.style.language == "en"

        with patch("fabulae.features.build.scene_builder.run_with_guards") as mock_guard:
            mock_guard.return_value = (
                SceneProseOutput(title="Test Title", content="English content."),
                type("Result", (), {"passed": True, "skipped": True})(),
            )
            # Also mock generate_continuity_summary since it's called after scene building
            with patch(
                "fabulae.features.build.pipelines.sequential.generate_continuity_summary",
                new_callable=AsyncMock,
                return_value="Summary of the scene.",
            ):
                # Use non-enhanced mode for simpler mocking
                options = BuildOptions(enhanced=False)
                asyncio.run(build_project(project, config, expected_language=project.style.language, options=options))

        # Verify guards were called with expected language
        assert mock_guard.call_count > 0
        call_kwargs = mock_guard.call_args[1]
        assert call_kwargs.get("expected_language") == "en"

    def test_build_scene_builder_passes_expected_language(self, tmp_path: Path) -> None:
        """scene_builder.build_scene passes expected_language to run_with_guards."""
        import asyncio

        from fabulae.features.build.scene_builder import build_scene
        from fabulae.features.build.schemas import SceneProseOutput
        from fabulae.llm import LLMConfig
        from fabulae.models import Beat, Plot, Project, ProjectConfig, Scene

        project = Project(
            config=ProjectConfig(version="0.1.0"),
            plot=Plot(
                premise="Test",
                format="short-story",
                scenes=[Scene(id="scene-01", summary="Test", beats=[Beat(id="b-01", kind="opening")])],
            ),
        )
        scene = project.plot.scenes[0]
        config = LLMConfig(model="test")

        with patch("fabulae.features.build.scene_builder.run_with_guards") as mock_guard:
            mock_guard.return_value = (
                SceneProseOutput(title="Test Title", content="German content."),
                type("Result", (), {"passed": True, "skipped": False})(),
            )
            result = asyncio.run(build_scene(scene, project, "", config, expected_language="de"))

        assert result.content == "German content."
        # Verify expected_language was passed
        call_kwargs = mock_guard.call_args[1]
        assert call_kwargs["expected_language"] == "de"


class TestEnhancedBuild:
    """Tests for enhanced build features (hooks, beat tracking)."""

    def test_enhanced_scene_prose_output_schema(self) -> None:
        """EnhancedSceneProseOutput validates correctly."""
        from fabulae.features.build.schemas import (
            BeatProseOutput,
            EnhancedSceneProseOutput,
            SceneHook,
        )

        output = EnhancedSceneProseOutput(
            title="Door Opens",
            hook=SceneHook(hook_type="action", content="The door burst open."),
            beats=[
                BeatProseOutput(beat_id="beat-01", prose="First beat content.", word_count=3),
                BeatProseOutput(beat_id="beat-02", prose="Second beat content.", word_count=3),
            ],
        )
        assert output.hook is not None
        assert output.hook.hook_type == "action"
        assert len(output.beats) == 2

    def test_enhanced_fragment_prose_output_schema(self) -> None:
        """EnhancedFragmentProseOutput validates correctly."""
        from fabulae.features.build.schemas import (
            EnhancedFragmentProseOutput,
            SceneHook,
        )

        output = EnhancedFragmentProseOutput(
            hook=SceneHook(hook_type="image", content="Snow fell silently."),
            content="The full fragment content here.",
        )
        assert output.hook is not None
        assert output.hook.hook_type == "image"
        assert "full fragment" in output.content

    def test_enhanced_stanza_prose_output_schema(self) -> None:
        """EnhancedStanzaProseOutput validates correctly."""
        from fabulae.features.build.schemas import (
            EnhancedStanzaProseOutput,
            SceneHook,
        )

        output = EnhancedStanzaProseOutput(
            hook=SceneHook(hook_type="question", content="What dreams may come?"),
            lines=["First line of poetry", "Second line of poetry"],
        )
        assert output.hook is not None
        assert output.hook.hook_type == "question"
        assert len(output.lines) == 2

    def test_scene_output_with_hook_and_beats(self) -> None:
        """SceneOutput accepts hook and beats."""
        from fabulae.features.build.schemas import (
            BeatProseOutput,
            SceneHook,
            SceneOutput,
        )

        output = SceneOutput(
            scene_id="scene-01",
            hook=SceneHook(hook_type="dialog", content='"We need to leave now."'),
            beats=[
                BeatProseOutput(beat_id="beat-01", prose="Action scene.", word_count=2),
            ],
            content="Full scene content.",
            word_count=3,
        )
        assert output.hook is not None
        assert output.hook.hook_type == "dialog"
        assert len(output.beats) == 1

    def test_extract_enhanced_scene_text(self) -> None:
        """extract_enhanced_scene_text extracts all prose for language detection."""
        from fabulae.features.build.scene_builder import extract_enhanced_scene_text
        from fabulae.features.build.schemas import (
            BeatProseOutput,
            EnhancedSceneProseOutput,
            SceneHook,
        )

        output = EnhancedSceneProseOutput(
            title="Hook Scene",
            hook=SceneHook(hook_type="action", content="Hook text here."),
            beats=[
                BeatProseOutput(beat_id="beat-01", prose="Beat one prose.", word_count=3),
                BeatProseOutput(beat_id="beat-02", prose="Beat two prose.", word_count=3),
            ],
        )

        extracted = extract_enhanced_scene_text(output)
        assert "Hook text here." in extracted
        assert "Beat one prose." in extracted
        assert "Beat two prose." in extracted

    def test_extract_enhanced_fragment_text(self) -> None:
        """extract_enhanced_fragment_text extracts all prose for language detection."""
        from fabulae.features.build.scene_builder import extract_enhanced_fragment_text
        from fabulae.features.build.schemas import (
            EnhancedFragmentProseOutput,
            SceneHook,
        )

        output = EnhancedFragmentProseOutput(
            hook=SceneHook(hook_type="image", content="Opening image."),
            content="Main fragment content.",
        )

        extracted = extract_enhanced_fragment_text(output)
        assert "Opening image." in extracted
        assert "Main fragment content." in extracted

    def test_extract_enhanced_stanza_text(self) -> None:
        """extract_enhanced_stanza_text extracts all text for language detection."""
        from fabulae.features.build.scene_builder import extract_enhanced_stanza_text
        from fabulae.features.build.schemas import (
            EnhancedStanzaProseOutput,
            SceneHook,
        )

        output = EnhancedStanzaProseOutput(
            hook=SceneHook(hook_type="question", content="Shall I compare thee?"),
            lines=["Line one", "Line two"],
        )

        extracted = extract_enhanced_stanza_text(output)
        assert "Shall I compare thee?" in extracted
        assert "Line one" in extracted
        assert "Line two" in extracted

    def test_build_options_defaults(self) -> None:
        """BuildOptions has correct defaults."""
        from fabulae.features.build.schemas import BuildOptions

        options = BuildOptions()
        assert options.pipeline == "sequential"
        assert options.enhanced is True
        assert options.sliding_window_size == 5

    def test_enhanced_scene_prompt_includes_prior_hooks(self) -> None:
        """Enhanced scene prompt includes prior hooks for diversity."""
        from fabulae.features.build.prompts import build_enhanced_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_enhanced_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A story about testing.",
            prior_hooks=["The door slammed shut.", "She ran into the night."],
        )

        assert "Previous Hooks" in prompt
        assert "The door slammed shut." in prompt
        assert "She ran into the night." in prompt
        assert "beat-01" in prompt

    def test_beatless_scene_prompt_requests_one_complete_beat(self) -> None:
        from fabulae.features.build.prompts import build_enhanced_scene_prompt
        from fabulae.models import Scene

        prompt = build_enhanced_scene_prompt(Scene(id="scene-01"), [], None, [], None, "", "A brief tale.")
        assert "one beat" in prompt.lower()
        assert "beat-01" in prompt

    def test_cli_shows_pipeline_and_enhanced_options(self) -> None:
        """Build CLI shows --pipeline and --enhanced options."""
        result = runner.invoke(app, ["build", "--help"])
        output = strip_ansi(result.output)
        assert "--pipeline" in output
        assert "--enhanced" in output
        assert "sequential" in output.lower() or "batch" in output.lower()


class TestPipelineAutoSelection:
    """Tests for automatic pipeline mode selection based on model size."""

    def test_large_model_defaults_to_batch(self, tmp_path: Path) -> None:
        """Large models default to batch pipeline when no --pipeline flag is given."""
        create_short_story_project(tmp_path)

        with patch("fabulae.features.build.cli.build_project", new_callable=AsyncMock) as mock_build:
            mock_build.return_value = BuildOutput(
                metadata=BuildMetadata(
                    project_name="Test",
                    format="short-story",
                    model="gpt-4o",
                    temperature=0.7,
                    timestamp=datetime.now(),
                    version="0.1.0",
                ),
                scenes=[SceneOutput(scene_id="s-01", content="Test", word_count=1)],
                full_text="Test",
                total_word_count=1,
            )

            result = runner.invoke(app, ["build", str(tmp_path), "--model", "gpt-4o", "--seed", "1"])
            output = strip_ansi(result.output)
            assert "Pipeline: batch" in output

    def test_small_model_defaults_to_sequential(self, tmp_path: Path) -> None:
        """Small models default to sequential pipeline when no --pipeline flag is given."""
        create_short_story_project(tmp_path)

        with patch("fabulae.features.build.cli.build_project", new_callable=AsyncMock) as mock_build:
            mock_build.return_value = BuildOutput(
                metadata=BuildMetadata(
                    project_name="Test",
                    format="short-story",
                    model="llama:7b",
                    temperature=0.7,
                    timestamp=datetime.now(),
                    version="0.1.0",
                ),
                scenes=[SceneOutput(scene_id="s-01", content="Test", word_count=1)],
                full_text="Test",
                total_word_count=1,
            )

            result = runner.invoke(app, ["build", str(tmp_path), "--model", "llama:7b", "--seed", "1"])
            output = strip_ansi(result.output)
            assert "Pipeline: sequential" in output

    def test_explicit_pipeline_flag_overrides_auto(self, tmp_path: Path) -> None:
        """Explicit --pipeline flag overrides auto-detection."""
        create_short_story_project(tmp_path)

        with patch("fabulae.features.build.cli.build_project", new_callable=AsyncMock) as mock_build:
            mock_build.return_value = BuildOutput(
                metadata=BuildMetadata(
                    project_name="Test",
                    format="short-story",
                    model="gpt-4o",
                    temperature=0.7,
                    timestamp=datetime.now(),
                    version="0.1.0",
                ),
                scenes=[SceneOutput(scene_id="s-01", content="Test", word_count=1)],
                full_text="Test",
                total_word_count=1,
            )

            result = runner.invoke(
                app, ["build", str(tmp_path), "--model", "gpt-4o", "--pipeline", "sequential", "--seed", "1"]
            )
            output = strip_ansi(result.output)
            assert "Pipeline: sequential" in output


class TestHookRendering:
    """Tests for distinct rendering of SceneHook objects."""

    def _create_metadata(self) -> BuildMetadata:
        return BuildMetadata(
            project_name="Hook Test",
            format="novel",
            seed=42,
            model="test-model",
            temperature=0.7,
            timestamp=datetime(2024, 1, 15, 14, 30, 52),
            version="0.1.0",
        )

    def test_combine_scenes_renders_hooks_as_italic(self) -> None:
        """_combine_scenes renders hooks as italic markdown before content."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(
                scene_id="s-01",
                title="Opening",
                hook=SceneHook(hook_type="action", content="The door burst open."),
                content="Beat prose follows here.",
                word_count=10,
            ),
        ]
        result = _combine_scenes(scenes)
        assert "*The door burst open.*" in result
        assert result.index("*The door burst open.*") < result.index("Beat prose follows here.")

    def test_combine_scenes_without_hooks(self) -> None:
        """_combine_scenes works normally when scenes have no hooks."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(scene_id="s-01", title="Opening", content="Scene content.", word_count=2),
        ]
        result = _combine_scenes(scenes)
        assert "Scene content." in result
        assert "*" not in result.split("Scene content.")[0]  # No italic before content

    def test_combine_chapters_includes_scene_hooks(self) -> None:
        """_combine_chapters renders scene hooks within chapters."""
        from fabulae.features.build.service import _combine_chapters

        chapters = [
            ChapterOutput(
                chapter_id="ch-01",
                title="Chapter One",
                scenes=[
                    SceneOutput(
                        scene_id="s-01",
                        title="Scene A",
                        hook=SceneHook(hook_type="dialog", content='"Run!" she screamed.'),
                        content="The chaos erupted.",
                        word_count=5,
                    ),
                ],
                word_count=5,
            ),
        ]
        result = _combine_chapters(chapters)
        assert "# Chapter One" in result
        assert '*"Run!" she screamed.*' in result
        assert "The chaos erupted." in result

    def test_format_chapter_md_renders_hooks(self) -> None:
        """_format_chapter renders scene hooks as italic in markdown."""
        from fabulae.features.build.writer import _format_chapter

        chapter = ChapterOutput(
            chapter_id="ch-01",
            title="Test Chapter",
            scenes=[
                SceneOutput(
                    scene_id="s-01",
                    title="Scene One",
                    hook=SceneHook(hook_type="tension", content="Something was wrong."),
                    content="Main scene content.",
                    word_count=5,
                ),
            ],
            word_count=5,
        )
        result = _format_chapter(chapter, "md")
        assert "*Something was wrong.*" in result
        assert result.index("*Something was wrong.*") < result.index("Main scene content.")

    def test_format_chapter_html_renders_hooks_with_class(self) -> None:
        """_format_chapter renders scene hooks with .hook CSS class in HTML."""
        from fabulae.features.build.writer import _format_chapter

        chapter = ChapterOutput(
            chapter_id="ch-01",
            title="Test Chapter",
            scenes=[
                SceneOutput(
                    scene_id="s-01",
                    hook=SceneHook(hook_type="image", content="Dawn broke over the valley."),
                    content="The journey began.",
                    word_count=5,
                ),
            ],
            word_count=5,
        )
        result = _format_chapter(chapter, "html")
        assert '<p class="hook">Dawn broke over the valley.</p>' in result

    def test_format_chapter_txt_renders_hooks_plain(self) -> None:
        """_format_chapter renders hooks as plain text in txt format."""
        from fabulae.features.build.writer import _format_chapter

        chapter = ChapterOutput(
            chapter_id="ch-01",
            title="Test Chapter",
            scenes=[
                SceneOutput(
                    scene_id="s-01",
                    hook=SceneHook(hook_type="question", content="Who would survive?"),
                    content="Main content.",
                    word_count=3,
                ),
            ],
            word_count=3,
        )
        result = _format_chapter(chapter, "txt")
        assert "Who would survive?" in result
        # No italic markers in plain text
        assert "*Who would survive?*" not in result

    def test_write_fragments_with_hooks(self, tmp_path: Path) -> None:
        """Writer renders fragment hooks in individual fragment files."""
        output = BuildOutput(
            metadata=BuildMetadata(
                project_name="Test",
                format="micro-prose",
                model="test",
                temperature=0.7,
                timestamp=datetime.now(),
                version="0.1.0",
            ),
            fragments=[
                FragmentOutput(
                    fragment_id="frag-01",
                    hook=SceneHook(hook_type="image", content="Snow fell silently."),
                    content="The village slept.",
                    word_count=5,
                ),
            ],
            full_text="*Snow fell silently.*\n\nThe village slept.",
            total_word_count=5,
        )
        output_dir = tmp_path / "output"
        write_build_output(output, output_dir, "md")

        content = (output_dir / "fragments" / "01-frag-01.md").read_text()
        assert "*Snow fell silently.*" in content
        assert "The village slept." in content

    def test_format_chapter_no_hook_no_extra_formatting(self) -> None:
        """_format_chapter produces no hook formatting when scene has no hook."""
        from fabulae.features.build.writer import _format_chapter

        chapter = ChapterOutput(
            chapter_id="ch-01",
            title="Test Chapter",
            scenes=[
                SceneOutput(scene_id="s-01", content="Just content.", word_count=2),
            ],
            word_count=2,
        )
        result = _format_chapter(chapter, "md")
        assert "Just content." in result
        assert '<p class="hook">' not in result


class TestShortStorySceneBreaks:
    """Tests for TASK-12: short-story scene breaks instead of ## headers."""

    def test_combine_scenes_short_story_uses_scene_breaks(self) -> None:
        """Short-story format uses --- scene breaks instead of ## headers."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(scene_id="s-01", title="First", content="Scene one.", word_count=2),
            SceneOutput(scene_id="s-02", title="Second", content="Scene two.", word_count=2),
        ]
        result = _combine_scenes(scenes, fmt="short-story")
        assert "## First" not in result
        assert "## Second" not in result
        assert "---" in result
        assert "Scene one." in result
        assert "Scene two." in result

    def test_combine_scenes_short_story_no_break_before_first(self) -> None:
        """Short-story format does not insert a scene break before the first scene."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(scene_id="s-01", title="First", content="Scene one.", word_count=2),
            SceneOutput(scene_id="s-02", title="Second", content="Scene two.", word_count=2),
        ]
        result = _combine_scenes(scenes, fmt="short-story")
        # The result should start with the first scene content, not a break
        assert not result.strip().startswith("---")

    def test_combine_scenes_novel_keeps_headers(self) -> None:
        """Novel format keeps ## headers (unchanged behavior)."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(scene_id="s-01", title="First", content="Scene one.", word_count=2),
            SceneOutput(scene_id="s-02", title="Second", content="Scene two.", word_count=2),
        ]
        result = _combine_scenes(scenes, fmt="novel")
        assert "## First" in result
        assert "## Second" in result
        assert "---" not in result

    def test_combine_scenes_default_keeps_headers(self) -> None:
        """Default (no fmt) keeps ## headers for backward compat."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(scene_id="s-01", title="Opening", content="Content.", word_count=1),
        ]
        result = _combine_scenes(scenes)
        assert "## Opening" in result

    def test_combine_scenes_short_story_with_hooks(self) -> None:
        """Short-story scene breaks work correctly with hooks."""
        from fabulae.features.build.service import _combine_scenes

        scenes = [
            SceneOutput(
                scene_id="s-01",
                title="First",
                hook=SceneHook(hook_type="action", content="Door opens."),
                content="Scene one.",
                word_count=2,
            ),
            SceneOutput(
                scene_id="s-02",
                title="Second",
                hook=SceneHook(hook_type="dialog", content="'Hello,' she said."),
                content="Scene two.",
                word_count=2,
            ),
        ]
        result = _combine_scenes(scenes, fmt="short-story")
        assert "*Door opens.*" in result
        assert "---" in result
        assert "*'Hello,' she said.*" in result

    def test_strip_markdown_converts_hr_to_scene_break(self) -> None:
        """_strip_markdown converts --- to * * * for visible scene breaks in text."""
        from fabulae.features.build.writer import _strip_markdown

        text = "Scene one.\n\n---\n\nScene two."
        result = _strip_markdown(text)
        assert "* * *" in result
        assert "---" not in result


class TestFormatProseDifferentiation:
    """Tests for TASK-13: per-format prose differentiation in build prompts."""

    def test_novel_system_prompt_includes_format_guidelines(self) -> None:
        """Novel system prompt includes novel-specific prose guidelines."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None, fmt="novel")
        assert "novel" in prompt.lower()
        assert "immersive" in prompt.lower() or "atmosphere" in prompt.lower()

    def test_novella_system_prompt_includes_format_guidelines(self) -> None:
        """Novella system prompt includes novella-specific prose guidelines."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None, fmt="novella")
        assert "novella" in prompt.lower()
        assert "earn" in prompt.lower() or "momentum" in prompt.lower()

    def test_short_story_system_prompt_includes_format_guidelines(self) -> None:
        """Short-story system prompt includes short-story-specific prose guidelines."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None, fmt="short-story")
        assert "short story" in prompt.lower()
        assert "compression" in prompt.lower() or "economical" in prompt.lower() or "economy" in prompt.lower()

    def test_enhanced_novel_system_prompt_includes_format_guidelines(self) -> None:
        """Enhanced novel system prompt includes novel-specific prose guidelines."""
        from fabulae.features.build.prompts import build_enhanced_scene_system_prompt

        prompt = build_enhanced_scene_system_prompt(style=None, fmt="novel")
        assert "novel" in prompt.lower()

    def test_enhanced_short_story_system_prompt_includes_format_guidelines(self) -> None:
        """Enhanced short-story system prompt includes short-story-specific prose guidelines."""
        from fabulae.features.build.prompts import build_enhanced_scene_system_prompt

        prompt = build_enhanced_scene_system_prompt(style=None, fmt="short-story")
        assert "short story" in prompt.lower()

    def test_no_format_guidelines_without_fmt(self) -> None:
        """System prompt without fmt has no format-specific guidelines."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)
        # Should not contain format-specific text when no fmt given
        assert "you are writing a novel" not in prompt.lower()
        assert "you are writing a novella" not in prompt.lower()
        assert "you are writing a short story" not in prompt.lower()

    def test_format_prose_guidelines_returns_empty_for_poem(self) -> None:
        """Poem format returns no format-specific prose guidelines."""
        from fabulae.features.build.prompts import _format_prose_guidelines

        assert _format_prose_guidelines("poem") == []

    def test_format_prose_guidelines_returns_empty_for_none(self) -> None:
        """None format returns no format-specific prose guidelines."""
        from fabulae.features.build.prompts import _format_prose_guidelines

        assert _format_prose_guidelines(None) == []


class TestStandardPromptParity:
    """Tests for TASK-14: standard prompts backporting key enhanced features."""

    def test_standard_scene_system_prompt_has_inner_thought(self) -> None:
        """Standard scene system prompt mentions inner thought/interiority."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)
        assert "inner thought" in prompt.lower() or "interiority" in prompt.lower()

    def test_standard_scene_system_prompt_has_sensory_details(self) -> None:
        """Standard scene system prompt mentions multi-sensory grounding."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)
        assert "auditory" in prompt.lower() or "olfactory" in prompt.lower() or "tactile" in prompt.lower()

    def test_standard_scene_system_prompt_has_desire_flaw_dialogue(self) -> None:
        """Standard scene system prompt mentions desire/need/flaw shaping dialogue."""
        from fabulae.features.build.prompts import build_scene_system_prompt

        prompt = build_scene_system_prompt(style=None)
        assert "desire" in prompt.lower()
        assert "flaw" in prompt.lower()

    def test_standard_scene_prompt_uses_detailed_location(self) -> None:
        """Standard scene prompt uses detailed location formatting (sensory details)."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene, WorldFact

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            location="loc-01",
            beats=[Beat(id="beat-01", kind="opening")],
        )
        location = WorldFact(
            id="loc-01", type="location", name="Old Library", facts=["Dusty shelves", "Flickering lamplight"]
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=location,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "Sensory details" in prompt
        assert "Dusty shelves" in prompt

    def test_standard_scene_prompt_instructions_mention_inner_thoughts(self) -> None:
        """Standard scene user prompt instructions mention inner thoughts."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "inner thoughts" in prompt.lower()

    def test_standard_scene_prompt_instructions_mention_attribution(self) -> None:
        """Standard scene user prompt instructions mention varied attribution."""
        from fabulae.features.build.prompts import build_scene_prompt
        from fabulae.models import Beat, Scene

        scene = Scene(
            id="scene-01",
            summary="Test scene",
            beats=[Beat(id="beat-01", kind="opening")],
        )

        prompt = build_scene_prompt(
            scene=scene,
            characters=[],
            location=None,
            world_facts=[],
            style=None,
            prior_context="",
            premise="A test story.",
        )

        assert "attribution" in prompt.lower()
