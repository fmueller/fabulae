---
id: T-004-check
title: Check narrative quality
status: todo
priority: medium
spec_ref: specs/v0.2.0.md#semantic-checks
dependencies:
    - T-003-simple-tui
updated_at: "2026-12-12T20:25:35Z"
---

# T-004-check Check narrative quality

## Description

Legacy TASK-2. Add [semantic checks](../../specs/v0.2.0.md#semantic-checks) for consistency, pacing, characters, world and craft.

## Acceptance

- `check` identifies narrative issues in structurally valid projects without changing project files. `validate` remains a structural check.

## Verification Notes

- Run both commands on a valid project with a contradiction. Stub model responses for findings and for a clean report.
