---
name: control-directory
description: Resolve shared Specle records and worktree-local paths.
usage: Use before a skill accesses Specle records or local selectors.
specle_managed: true
specle_version: "1.1.0"
---

# Control directory

1. Run `specle paths` in the current worktree and use its resolved paths for this operation. If resolution fails, report the diagnostic and stop the affected operation.
2. Use the returned shared paths for changes, archive, capabilities, sessions and context; use the returned local paths for `current-change` and `current-sidecars`. Do not append `.specle` to the control path or infer shared records from the Git metadata location.
3. Apply the shared control-directory, locking and reservation policies to the resolved paths. Preserve any caller-specific exception, including read-only session listing behaviour.
