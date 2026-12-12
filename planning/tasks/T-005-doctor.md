---
id: T-005-doctor
title: Diagnose the local environment
status: todo
priority: medium
spec_ref: specs/v0.2.0.md#environment-diagnostics
dependencies:
    - T-003-simple-tui
updated_at: "2026-12-12T20:25:35Z"
---

# T-005-doctor Diagnose the local environment

## Description

Legacy TASK-3. Add [environment diagnostics](../../specs/v0.2.0.md#environment-diagnostics) to the CLI.

## Acceptance

- `doctor` reports versions, configuration, project validity, connectivity and model availability without exposing secrets.

## Verification Notes

- Stub a working and an unreachable provider. Check that local diagnostics survive connection failure and a sentinel API key never appears.
