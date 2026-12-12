---
id: T-008-build-integrity
title: Protect draft output and reject empty narratives
status: completed
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:45:06Z"
---

# T-008-build-integrity Protect draft output and reject empty narratives

## Description

Protect existing drafts during [release readiness](../../specs/v0.1.0.md#release-readiness) testing. Same-second builds reused the output directory. A model returning no beats produced only headings.

## Acceptance

- Never overwrite a previous build. Record the actual output path in history. Reject empty model prose rather than reporting a successful empty draft.

## Verification Notes

- Exercise colliding timestamp and seed, empty responses and normal builds on all five formats.

## Implementation Notes

- 2026-12-12T22:45:06Z: Reserve distinct draft directories and record actual paths. Reject blank narrative and record cancellations.
- 2026-12-12T22:45:06Z: verification pass
