---
id: T-009-provider-settings
title: Honor configured model settings across CLI generation
status: completed
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:45:06Z"
---

# T-009-provider-settings Honor configured model settings across CLI generation

## Description

The installed CLI sent the default model and temperature despite configured values. Restore the documented provider selection for [release readiness](../../specs/v0.1.0.md#release-readiness).

## Acceptance

- Create, build and suggestions use configured model and temperature settings when CLI options are omitted. Explicit options still take precedence.

## Verification Notes

- Inspect requests to a local provider fixture with environment settings and explicit overrides, including zero temperature.

## Implementation Notes

- 2026-12-12T22:45:06Z: Apply provider environment settings to shared CLI options.
- 2026-12-12T22:45:06Z: verification pass
