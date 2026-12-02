# Rename specs storage to queued

## Problem

`.specle/specs/` currently holds defined and in-progress work items, including changes, bugfixes, refactors and spikes. The name should instead be available for the future authoritative specifications that describe the current system. Path names and construction are also repeated across the code, making future changes to the worktree-relative Specle root unnecessarily difficult.

## Intended outcome

Rename the collection of unarchived work items from `.specle/specs/` to `.specle/queued/`. A queued item remains in the collection through its lifecycle until completion or cancellation archives it. Keep completed and cancelled records under `.specle/archive/`. Reserve `.specle/specs/` for a future authoritative-specification capability; this change does not implement that capability or extract requirements into it.

Centralise Specle directory names and worktree-root-relative paths as authoritative constants and a shared path interface. All code that locates Specle records must use that shared source; do not repeatedly embed directory names or reconstruct paths in individual consumers. Compute reusable paths once for the worktree and use them throughout the implementation. The existing `SpeclePaths` abstraction is a starting point and should be reconciled rather than duplicated.

Audit the CLI, lifecycle and record handling, delivery and sync, skills, blueprint guidance, policies, documentation and affected tests for the new collection path. Preserve work-item lifecycle and archive behavior. Keep the currently active worktree selection intact while defining this queued change. This definition does not authorize an API or schema version bump or implementation of the future authoritative specs feature.

## Verification

Exercise discovery and lifecycle operations on `.specle/queued/`, archive and sync behavior, and consistent path resolution from the worktree root. Verify representative CLI and skill workflows using outcome-focused tests. Review source usage to ensure the directory names and reusable paths have one authoritative definition rather than duplicated path literals or ad hoc reconstruction.
