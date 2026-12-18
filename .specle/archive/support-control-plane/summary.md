# Summary: Shared Specle control plane

## Summary

Specle can share authoritative specifications, capability records and session associations across worktrees while keeping each worktree’s active selection local.

## Outcome

Sessions can work against a common control directory with coordinated short locks and reservations. Completion and archival are separate operations, so finished delivery can be recorded locally before `syncspecs` archives the specification.

## What changed

Worktree bindings select the shared control directory, and per-spec session records coordinate ownership across sessions. Pause recovery uses the recorded worktree for Git refs, and control-directory paths are used for shared records and inventory. Completion readiness is represented by an ignored `.completed.json` after final delivery succeeds.

## Key decisions and limits

A worktree using separately stored Git metadata must configure its control-directory binding manually. A control directory may be outside the project worktree and does not have to be version controlled.
