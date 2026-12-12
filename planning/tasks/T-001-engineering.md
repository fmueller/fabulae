---
id: T-001-engineering
title: Make checkout and distribution checks reproducible
status: completed
priority: high
spec_ref: specs/v0.1.0.md#engineering-checks
dependencies: []
updated_at: "2026-12-12T21:22:49Z"
---

# T-001-engineering Make checkout and distribution checks reproducible

## Description

Replace parallel trackers with Taskrail and make the [engineering checks](../../specs/v0.1.0.md#engineering-checks) reproduce the source and installed CLI workflows.

## Acceptance

- Document a clean checkout and use the same non-mutating Python gates locally and in CI.
- Verify Taskrail links and keep future product work open.
- Build the sdist and wheel, test the installed CLI without dev dependencies and restrict publishing to checked artifacts.

## Verification Notes

- Run `bash scripts/check.sh`, `bash scripts/check-dist.sh` and the Python endpoint tests. Reject a mismatched release tag without uploading anything.

## Implementation Notes

- 2026-12-12T21:22:49Z: Replaced duplicate tracking, aligned local checks and CI, and tested packaged templates and CLI dependencies.
- 2026-12-12T21:22:49Z: verification pass
