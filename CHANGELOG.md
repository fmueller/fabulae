# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Conventional Commits](https://www.conventionalcommits.org/).

## [Unreleased]

### Added

- Wheels and source distributions include the third-party license inventory and upstream notices alongside Fabulae's Apache-2.0 license.
- Short-story scene breaks — `---` separators replace `## title` headers; text output renders as `* * *`
- Per-format prose differentiation — novel (expansive), novella (focused), short-story (economical) guidelines in system prompts
- Standard scene prompts strengthened — detailed locations, inner thought, multi-sensory grounding, varied dialogue attribution (was enhanced-only)
- Prose craft guidelines in build prompts — show-don't-tell, anti-purple-prose, sentence variation, tangible details, scene entry/exit
- Distinct rendering of scene hooks in build output — italic in markdown/text, `<p class="hook">` in HTML using existing CSS
- Enriched continuity summaries with dialogue thread and emotional state tracking for better scene-to-scene coherence
- Word count targets in build scene prompts — format-aware defaults per beat (novel ~400, novella ~250, short-story ~150) with scene-level totals
- Dialogue craft guidelines in build prompts — speaker paragraph breaks, varied attribution, proportion balance
- Character desire/need/flaw now included in standard build prompts (was enhanced-only)
- Scene title generation in build — LLM produces short 2-5 word titles instead of using summaries as headers
- `title` field on Scene model with `--title` option in scene add/edit CLI
- `BuildProgress` class with dual timer for build feature
- HTTP 400 to non-retryable errors; clean up empty response patterns
- Skip retries for HTTP 404/422 errors in JSON guard
- Increased JSON retries to all create pipelines
- Specific JSON error types for preamble text and unescaped chars
- JSON output guard for small LLM reliability
- Enhanced build command with pipeline options
- Info messages for language guard reprompts
- Language guard correction prompts for create and build

### Changed

- `mise run setup` installs Lefthook for local author, commit message, Python and pre-push checks.
- Taskrail now tracks work in versioned specs and linked tasks.
- Unified warning indicator to `⚠` across codebase
- Removed `JsonGuardConfig`, consolidated JSON retry logic across pipelines
- Unified small model detection messages across create and build
- Unified guard configuration between build and create commands

### Removed

- Retired the duplicate board, scratchpad and OpenSpec workflow. See the [migration decision](docs/decisions/0001-tracking.md).

### Fixed

- Project edits retain the novel template's plot pattern. A failed YAML write or invalid generation no longer replaces a working project with incomplete files.
- Builds keep separate drafts when their timestamps and seeds match. Empty model responses fail instead of producing a successful draft with no narrative.
- CLI generation honors the configured model, temperature and seed. Prose outlines now use the chosen story shape and variation level.
- Sequential poem and micro-prose creation keeps the planned stanza and fragment IDs when a model repeats an ID.
- Installed wheels now include all five project templates and their `.gitignore` files. Runtime dependencies support the CLI's Pydantic AI API and Python 3.10 TOML fallback.
- Pipeline selection always defaulting to sequential regardless of model size
- Retry callback firing on exhausted final attempt
- Prioritize explicit size over keyword patterns in small model detection
- Build language guard tests made self-contained
- YAML parse errors in build command now produce clean error output
