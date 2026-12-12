---
id: T-002-release-review
title: Review v0.1.0 blockers and third-party notices
status: blocked
priority: high
spec_ref: specs/v0.1.0.md#release-readiness
dependencies:
    - T-001-engineering
updated_at: "2026-12-12T22:45:48Z"
---

# T-002-release-review Review v0.1.0 blockers and third-party notices

## Description

Resolve [release readiness](../../specs/v0.1.0.md#release-readiness). The previous handoff mentioned remaining bug fixes without identifying them. The February 2026 license inventory predates dependency updates.

## Acceptance

- Confirm the outstanding bug list with the maintainer. Record any blockers as tasks before proceeding.
- Reconcile the [audit](../../docs/THIRD_PARTY_LICENSE_AUDIT.md) with the release lock and include required notices in the artifacts.
- Check the release notes, package version, release commit and trusted publisher configuration for both indexes. This review does not authorize publication.

## Verification Notes

- Record the reviewed commit, CI results, distribution checksums and notice review. Run `RELEASE_TAG=v0.1.0 mise run check:dist`.

## Release review, 2026-12-12

- T-007 through T-012 passed local verification. All 1,635 tests passed on Python 3.10, 3.13 and 3.14, including 173 build tests across four previously skipped modules.
- The installed wheel created and validated all five formats and produced 15 Markdown, text and HTML drafts with matching history paths. A local HTTP fixture exercised the provider protocol. No live provider was configured, so prose quality remains unverified.
- GitHub had no open issues outside pull requests. Confirm the earlier bug list with the maintainer. Review [the requests update](https://github.com/fmueller/fabulae/pull/46) before freezing the lockfile and repeat the notice check if it changes.
- The lock contains 75 third-party package/version pairs after replacing pre-commit with Lefthook. Both distributions must include the reviewed inventory and the shared `propcache` and `yarl` notice. Record new checksums from the final CI build.
- The package reports `0.1.0`. The changelog is still Unreleased and there is no tag. The [successful Build on main](https://github.com/fmueller/fabulae/actions/runs/22685135584) covered `979eec6`, before these changes. Finalize the release notes and check the chosen commit on CI.
- Confirm the trusted publishers for `fmueller/fabulae` on PyPI (`publish.yml`) and TestPyPI (`publish-test.yml`). Neither workflow specifies an environment. Public project pages cannot confirm pending publishers.

## Implementation Notes

- 2026-12-12T21:49:05Z: verification fail
- 2026-12-12T21:49:05Z: Confirm remaining bugs with the maintainer and publisher settings on PyPI and TestPyPI. Finalize v0.1.0 notes and verify the release commit and artifacts on CI.
- 2026-12-12T22:14:26Z: Resolve reproduced release blockers, then recheck the installed CLI and publishing prerequisites.
- 2026-12-12T22:45:06Z: Six reproduced blockers passed local verification. Reassess release prerequisites.
- 2026-12-12T22:45:48Z: verification fail
- 2026-12-12T22:45:48Z: Confirm remaining bugs and trusted publishers for PyPI and TestPyPI. Finalize v0.1.0 notes and the intended tag target, then verify CI and artifact hashes on that commit. Live prose quality is untested.
