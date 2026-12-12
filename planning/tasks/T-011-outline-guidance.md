---
id: T-011-outline-guidance
title: Apply story shape and variation in default prose outlines
status: completed
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:45:06Z"
---

# T-011-outline-guidance Apply story shape and variation in default prose outlines

## Description

During [release readiness](../../specs/v0.1.0.md#release-readiness) checks, different requested story shapes and variation levels produced identical model requests in default outline mode.

## Acceptance

- Supply selected story structure and variation guidance to the outline model. Respect no-shape mode and keep the outline schema unchanged.

## Verification Notes

- Compare the actual requests for distinct shapes, variation levels and an unshaped outline using a fixed idea and seed.

## Implementation Notes

- 2026-12-12T22:45:06Z: Send selected shape and variation in outline prompts.
- 2026-12-12T22:45:06Z: verification pass
