---
id: T-012-collect-build-tests
title: Collect build tests in the default release checks
status: completed
priority: high
spec_ref: specs/v0.1.0.md#engineering-checks
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:45:06Z"
---

# T-012-collect-build-tests Collect build tests in the default release checks

## Description

The default [engineering checks](../../specs/v0.1.0.md#engineering-checks) excluded every test in the build feature directory. Two progress modules have matching filenames.

## Acceptance

- Collect all four build modules alongside create tests in the default suite and on CI.

## Verification Notes

- Compare `pytest --collect-only` against the test files on disk and run the Python matrix.

## Implementation Notes

- 2026-12-12T22:45:06Z: Collect build modules without collisions between progress test files.
- 2026-12-12T22:45:06Z: verification pass
