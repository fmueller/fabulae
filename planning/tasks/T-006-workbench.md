---
id: T-006-workbench
title: Extend the terminal workbench
status: todo
priority: medium
spec_ref: specs/v0.2.0.md#advanced-workbench
dependencies:
    - T-003-simple-tui
    - T-004-check
    - T-005-doctor
updated_at: "2026-12-12T20:25:35Z"
---

# T-006-workbench Extend the terminal workbench

## Description

Legacy TASK-4. The [advanced workbench](../../specs/v0.2.0.md#advanced-workbench) is a later proposal, outside the v0.2.0 milestone.

## Acceptance

- Integrate check, doctor and model suggestions. Support split views, search and filtering, Vim navigation, themes and build output preview.

## Verification Notes

- Exercise navigation, diagnostics and draft preview on a temporary project with a fake model. Verify that dismissing suggestions leaves content unchanged.
