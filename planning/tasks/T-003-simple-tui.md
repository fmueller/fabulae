---
id: T-003-simple-tui
title: Build the simple Textual workflow
status: todo
priority: high
spec_ref: specs/v0.2.0.md#simple-tui
dependencies: []
updated_at: "2026-12-12T20:25:35Z"
---

# T-003-simple-tui Build the simple Textual workflow

## Description

Legacy TASK-1, deferred to [v0.2.0](../../specs/v0.2.0.md#simple-tui). Reuse Textual and the feature services for the create, view, edit and build workflow.

## Acceptance

- A user can create a project, inspect and edit its content, save it and build a draft without leaving the terminal interface.

## Verification Notes

- Exercise the workflow with a fake model in a temporary directory. Reopen the saved project with the CLI and check the edit and output.
