"""Pydantic schemas for build command output."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

# Pipeline mode type
BuildPipelineMode = Literal["sequential", "batch"]


def _validate_stanza(lines: list[str]) -> list[str]:
    if not any(line.strip() for line in lines):
        raise ValueError("A stanza must contain at least one nonblank line")
    return lines


NonBlankText = Annotated[str, Field(pattern=r"\S")]
StanzaLines = Annotated[list[str], AfterValidator(_validate_stanza)]


@dataclass
class BuildOptions:
    """Configuration options for build command."""

    pipeline: BuildPipelineMode = "sequential"
    enhanced: bool = True  # Enable hooks and beat-level tracking
    sliding_window_size: int = 5  # Only used in sequential mode


class SceneHook(BaseModel):
    """Opening hook for a scene, fragment, or stanza."""

    hook_type: str = Field(description="Type: question, action, dialog, image, tension")
    content: str = Field(description="The hook text")


class BeatProseOutput(BaseModel):
    """Generated prose for a single beat within a scene."""

    beat_id: str
    prose: NonBlankText = Field(description="The generated prose for this beat")
    word_count: int = Field(ge=0)


class EnhancedSceneProseOutput(BaseModel):
    """LLM output schema for enhanced scene generation."""

    title: str = Field(description="Short scene title, 2-5 words")
    hook: SceneHook | None = None
    beats: list[BeatProseOutput] = Field(min_length=1)


class EnhancedFragmentProseOutput(BaseModel):
    """LLM output schema for enhanced fragment generation."""

    hook: SceneHook | None = None
    content: NonBlankText = Field(description="The generated prose content")


class EnhancedStanzaProseOutput(BaseModel):
    """LLM output schema for enhanced stanza generation."""

    hook: SceneHook | None = None  # Opening line that hooks
    lines: StanzaLines = Field(description="The lines of the stanza")


class BuildMetadata(BaseModel):
    """Metadata about a build run."""

    project_name: str
    format: str
    seed: int | None = None
    model: str
    temperature: float
    timestamp: datetime
    version: str


class SceneOutput(BaseModel):
    """Generated prose for a single scene."""

    scene_id: str
    chapter_id: str | None = None
    title: str | None = None
    hook: SceneHook | None = None
    beats: list[BeatProseOutput] = Field(default_factory=list)
    content: str = Field(description="The generated prose content for this scene")
    word_count: int = Field(ge=0)


class ChapterOutput(BaseModel):
    """Generated content for a chapter."""

    chapter_id: str
    title: str | None = None
    hook: SceneHook | None = None  # Chapter-level hook (from first scene)
    scenes: list[SceneOutput] = Field(default_factory=list)
    word_count: int = Field(ge=0)


class FragmentOutput(BaseModel):
    """Generated content for a micro-prose fragment."""

    fragment_id: str
    hook: SceneHook | None = None
    content: str = Field(description="The generated prose content for this fragment")
    word_count: int = Field(ge=0)


class StanzaOutput(BaseModel):
    """Generated content for a poem stanza."""

    stanza_id: str
    hook: SceneHook | None = None  # Opening line hook
    lines: list[str] = Field(default_factory=list)
    word_count: int = Field(ge=0)


class BuildOutput(BaseModel):
    """Complete build output for a project."""

    metadata: BuildMetadata
    chapters: list[ChapterOutput] | None = None
    scenes: list[SceneOutput] | None = None
    fragments: list[FragmentOutput] | None = None
    stanzas: list[StanzaOutput] | None = None
    poem: str | None = None
    full_text: str
    total_word_count: int = Field(ge=0)


class ContinuitySummary(BaseModel):
    """Summary of a scene for continuity threading."""

    summary: str = Field(description="Brief summary of key events and character development")
    open_threads: list[str] = Field(
        default_factory=list,
        description=(
            "Unresolved dialogue threads: promises, unanswered questions, unfinished arguments, or topics left hanging"
        ),
    )
    emotional_states: list[str] = Field(
        default_factory=list,
        description="Character emotional states at the end of the scene, e.g. 'Elena — determined but hiding guilt'",
    )


class SceneProseOutput(BaseModel):
    """LLM output schema for scene generation."""

    title: str = Field(description="Short scene title, 2-5 words")
    content: NonBlankText = Field(description="The generated prose content for this scene")


class FragmentProseOutput(BaseModel):
    """LLM output schema for fragment generation."""

    content: NonBlankText = Field(description="The generated prose content for this fragment")


class StanzaProseOutput(BaseModel):
    """LLM output schema for stanza generation."""

    lines: StanzaLines = Field(description="The lines of the stanza")


class PoemProseOutput(BaseModel):
    """LLM output schema for complete poem generation."""

    content: NonBlankText = Field(description="The complete poem text")


__all__ = [
    "BeatProseOutput",
    "BuildMetadata",
    "BuildOptions",
    "BuildOutput",
    "BuildPipelineMode",
    "ChapterOutput",
    "ContinuitySummary",
    "EnhancedFragmentProseOutput",
    "EnhancedSceneProseOutput",
    "EnhancedStanzaProseOutput",
    "FragmentOutput",
    "FragmentProseOutput",
    "PoemProseOutput",
    "SceneHook",
    "SceneOutput",
    "SceneProseOutput",
    "StanzaOutput",
    "StanzaProseOutput",
]
