---
id: T-010-create-validation
title: Keep invalid create results out of live project files
status: completed
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-007-safe-project-edits
updated_at: "2026-12-12T22:45:06Z"
---

# T-010-create-validation Keep invalid create results out of live project files

## Description

Failed generation wrote invalid YAML over valid story files during [release readiness](../../specs/v0.1.0.md#release-readiness) checks.

## Acceptance

- Validate generated projects before replacing live files. Preserve history and partial generation artifacts. Reject invalid results without a traceback.

## Verification Notes

- Simulate invalid output in temporary new and existing projects. Check existing content before and after, then retry with valid responses.

## Implementation Notes

- 2026-12-12T22:45:06Z: Validate before saving, including retained optional files. Protect direct writes, reject blank output and preserve failed diagnostics.
- 2026-12-12T22:45:06Z: verification pass
