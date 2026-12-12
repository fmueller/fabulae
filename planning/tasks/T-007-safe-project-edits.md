---
id: T-007-safe-project-edits
title: Prevent story data loss during project edits
status: completed
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:44:51Z"
---

# T-007-safe-project-edits Prevent story data loss during project edits

## Description

Protect existing YAML during [release readiness](../../specs/v0.1.0.md#release-readiness) testing. A character edit dropped the novel template's plot pattern and a file-size error truncated an existing plot.

## Acceptance

- Preserve plot pattern metadata across edits. A failed staged YAML write must leave the original project files intact.

## Verification Notes

- Round-trip the novel template, simulate a failed write, and validate the unchanged project.

## Implementation Notes

- 2026-12-12T22:44:51Z: Stage YAML changes, protect permissions and rollback copies, and maintain plot-pattern links through edits.
- 2026-12-12T22:44:51Z: verification pass
