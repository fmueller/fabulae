# Track work once in Taskrail

At `979eec6`, the board listed four open tasks and ten completed build improvements. The OpenSpec specs and archive held only placeholders. The board still assigned the simple TUI to v0.1.0 after `858ff84` moved it to v0.2.0. Keeping the board, a scratchpad and spec checklists synchronized had already failed.

[Taskrail](../../CONTRIBUTING.md#track-work-with-taskrail) now owns status and dependencies. The [specs](../../specs/README.md) describe acceptance boundaries and the [roadmap](../../ROADMAP.md) retains milestone intent. `taskrail validate` checks references, not delivery.

- TASK-1 through TASK-4 map to T-003 through T-006 in order. Their original descriptions survive in Git at `979eec6:backlog/tasks/`. The older screen and command sketches at `9ad2031:tasks/10-tui-simple.md` through `13-tui-advanced.md` are background, not approved scope.
- TASK-5 through TASK-14 describe the pipeline selection, titles, dialogue, length, continuity, hooks, craft, scene breaks and format-specific prompt changes recorded in the [changelog](../../CHANGELOG.md). Their implementations span `87f75fc` through `f6b07a8`. Recreating them as newly verified work would misstate the evidence.
- The previous handoff named no specific remaining release bugs. [T-002](../../planning/tasks/T-002-release-review.md) keeps that review open. The advanced workbench remains unscheduled despite its old v0.2.0 label.
