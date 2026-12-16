---
specle_managed: true
specle_version: "1.1.0"
name: cancel
specle_group: Integration
description: >-
  Archive one explicitly named active change as cancelled without claiming delivery.
usage: >-
  Use with a stable active spec name to cancel it immediately, including while paused.
lifecycle:
  accepts:
    - defined
    - estimated
    - designed
    - planned
    - distilled
    - spiking
    - paused
    - building
    - verified
    - approved
    - committed
    - review-findings
    - triaged
    - complete
    - cancelled
  transitions:
    - from: defined
      to: cancelled
    - from: estimated
      to: cancelled
    - from: designed
      to: cancelled
    - from: planned
      to: cancelled
    - from: distilled
      to: cancelled
    - from: spiking
      to: cancelled
    - from: paused
      to: cancelled
    - from: building
      to: cancelled
    - from: verified
      to: cancelled
    - from: approved
      to: cancelled
    - from: committed
      to: cancelled
    - from: review-findings
      to: cancelled
    - from: triaged
      to: cancelled
    - from: complete
      to: cancelled
    - from: cancelled
      to: cancelled
  terminal:
    - cancelled
---

# Cancel a change

Cancel one explicitly named active change when its intended work should end without claiming delivery. Cancellation archives durable history as `cancelled`; it is not a delivery method and does not replace `complete`.

## Short operation locks

Before checking and writing or clearing the current-change selector, acquire the exclusive specs collection lock with `specle lock --specs` and any other required resources as one set. Reread the selector after acquisition and keep the lock through the selector update. Release before user decisions or long-running work; reacquire and revalidate before changing it.

Lock the affected specs and appropriate `--specs` and `--archive` collections for coordinated cleanup and archival mutations. Follow `.agents/policies/locking.md` for acquisition, revalidation and release.

## Workflow

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

1. Require an explicit stable spec name and locate its active, unarchived directory. Cancellation is available at any status, including paused, without activation. If already archived, report that it is cancelled and do not mutate the archive. Resume any interrupted cancellation from its retained local recovery record rather than starting again.
2. Inspect the target, its pause record if present, its branch and exact protected stash ref, the local sidecar registry, active dependencies and relationships, and staged, unstaged and untracked changes. For a paused parent, use its `sidecars` list; for a selected active parent, use `current-sidecars` as the authority for locally active sidecars. Read the target record and sidecar records, specs and plans from their own pause records or the change-owned saved work where needed. Materialize the target spec and the retained sidecar files before removing the ref or branch, without restoring unrelated implementation work. Do not infer file ownership from Git status or from relationship metadata. Distinguish a dedicated change branch from the configured default branch; never delete the default branch.
3. Identify the changes belonging to the cancelled work and preserve unrelated content. If ownership or separation is ambiguous, present the concrete files and ask the user to decide before removing or overwriting anything. For active work use the pause workflow's inspection and, where helpful, a temporary protected snapshot as an internal recovery step; do not require a separate pause. Publish an ignored `.cancelled-pause.json` with the pause recovery schema and the exact change-owned recovery facts before cleanup; for paused work rename its existing `.paused.json` only after reading it, and for active work create the equivalent temporary record. Keep it updated as cleanup progresses so a later `cancel` can retry without activation.
4. Preserve every affected sidecar's specification and existing plans, including files held only in the change's saved work. Reset each affected sidecar to `defined` with all lifecycle progress reset, including `first_build_at`, activation, delivery, verification, review and status progress fields; preserve its identity, spec and plan files exactly as they are. Remove its link to the cancelled change and its pause record, and remove it from the active sidecar registry. It must be available for independent activation. Preserve separately developed sidecars and unrelated changes.
5. Remove the target from matching active dependency and sidecar relationships and clear its matching `current-change` selection. Remove the exact change-owned stash or protected ref and dedicated change branch when present. If that branch is checked out, first return to the configured default branch while preserving unrelated work; delete only the identified change branch, including its unmerged commits as part of the requested cancellation. Retain temporary recovery data through these operations and through the status update in the next step. Preserve unrelated refs and branches. If a cleanup operation fails, retain the information needed to retry, report the failure and leave the record unarchived; do not silently skip required cleanup.
6. Once the related work, links, stash and branch have been cleaned up, write `cancelled`, `updated_at` and `cancelled_at` durably while retaining the temporary cancellation recovery record. If the status is already `cancelled`, preserve the original cancellation timestamp and continue any unfinished cleanup. Then remove the temporary snapshot and associated pause recovery files, including `.paused.json` and `.cancelled-pause.json`, and archive under `.specle/archive/<name>/` only after cleanup succeeds. On retry, use the remaining recovery record or durable cancelled status to finish the remaining steps without repeating completed destructive operations. Leave individual spec lock files in place for `syncspecs` cleanup. Acquire specs and archive collection locks before archive mutations, releasing them before user decisions and reacquiring and rereading afterward. Reconcile the cancellation milestone when enabled. Report any open pull request or already-published work without claiming that deleting a local branch undoes it.

## Boundaries

- Do not infer sidecars or change relationships beyond explicit declarations. A missing declaration in the other direction is tolerated.
- Do not change a record that does not explicitly depend on the target or contain an exact concurrent-delivery relationship with it.
- Do not create a pull request, tracker item, delivery event, completion record, summary, or background watcher.
- Do not claim that cancellation undoes an existing commit, branch, pull request, merge, or published work.
- Archived cancelled records are immutable. Read-only workflows may explain them by name; lifecycle work requires a new change when later work is needed.

## Next

- No lifecycle action remains for the cancelled record.
- No related local cleanup remains.
