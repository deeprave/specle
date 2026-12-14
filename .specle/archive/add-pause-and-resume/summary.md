# Summary: Pause and resume active work

## Summary

Specle supports suspending and resuming active changes and sidecars while preserving their lifecycle state and related work.

## What changed

- Added the pause-spec workflow, recovery records, and suspended-state reporting.
- Defined sidecar activation, detachment, and recovery using the local sidecar registry and first-build evidence.
- Added cancellation cleanup for active and paused changes while preserving unrelated work and resetting affected sidecars.
- Added lifecycle validation, schemas, managed skill guidance, and integration coverage.

## Key decisions and limits

Pause and recovery are supported in the primary worktree. Cross-operation locking is deferred to add-spec-locking.
