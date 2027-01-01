---
specle_managed: true
specle_version: "1.1.0"
name: cancel
specle_group: Integration
description: >-
  Archive one explicitly named active change as cancelled without claiming delivery.
usage: >-
  Use with a stable active change name to cancel it immediately, including while paused.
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

Use the `control-directory` workflow before accessing Specle records.

Cancel one explicitly named active change when its intended work should end without claiming delivery. Cancellation records durable history as `cancelled`, leaving archival to `sync`; it is not a delivery method and does not replace `complete`.

Before cancellation changes a change or an associated sidecar, check its reservation under `.agents/policies/reservation.md`. Keep each affected reservation through cancellation cleanup and release it only after cancellation succeeds and the session no longer works on the change. Preserve unrelated reservations.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Before checking and writing or clearing the current-change selector, acquire the exclusive changes collection lock with `specle lock --changes` and any other required resources as one set. Reread the selector after acquisition and keep the lock through the selector update. Release before user decisions or long-running work; reacquire and revalidate before changing it.

Lock the affected changes and appropriate collections for coordinated cancellation cleanup. Use the `operation-locks` workflow.

## Workflow

Treat `release` as selected change-like work and `docs` as a named sidecar, preserving their applicable lifecycle, reservation and delivery safeguards. A docs sidecar does not require a detailed task plan; a release does not require a capability proposal or release-specific distillation. Preserve kind-specific requirements when reconciling findings and applying the workflow below.

When resetting a docs sidecar, preserve its `requirements.md` and any `acceptance.md`, including their contents captured in its pause record, so it remains independently restartable. Reset acceptance checkboxes for the fresh start.

Use the `milestones` workflow for any lifecycle milestone recorded by this skill.

Apply the lifecycle policy when recording a transition.

1. Require an explicit stable change name and locate its active, unarchived directory. Cancellation is available at any status, including paused, without activation. If already archived, report that it is cancelled and do not mutate the archive. If cancellation was interrupted, inspect the remaining change, pause data and work before continuing cleanup.
2. Inspect the target, its pause record if present, its branch and exact protected stash ref, the local sidecar registry, active dependencies and relationships, and staged, unstaged and untracked changes. For a paused parent, use its `sidecars` list; for a selected active parent, use `current-sidecars` as the authority for locally active sidecars. Read the target record and sidecar records, changes and plans from their own pause records or the change-owned saved work where needed. Materialize the target change and the retained sidecar files before removing the ref or branch, without restoring unrelated implementation work. Do not infer file ownership from Git status or from relationship metadata. Distinguish a dedicated change branch from the configured default branch; never delete the default branch.

   For a pause marker with `pending_renames`, use its ordered mappings to locate saved files under their former names and materialize them under their current names. Apply the mappings to retained live references. Do not apply the entire protected ref solely to cancel a change. Preserve the marker and ref if a mapped record or reference cannot be safely reconciled.
3. Identify the changes belonging to the cancelled work and preserve unrelated content. If ownership or separation is ambiguous, present the concrete files and ask the user to decide before removing or overwriting anything. For active work use the pause workflow's inspection and, where helpful, a temporary protected snapshot as an internal recovery step; do not require a separate pause. Keep any existing pause record until its saved work has been cleaned up.
Before resetting sidecars or removing the pause records, links or registry entries that identify them, use the `capability-merge` workflow in cancel mode to remove pending capability sections for the target and each affected sidecar that will be reset. Preserve confirmed capability text, separately developed sidecars and other changes' pending sections. Keep recoverable preimages and the identifying records until all required capability cleanup succeeds. If cleanup fails, report the remaining work and retain those records for retry.

4. If the identified dedicated change branch is checked out, use the `change-checkout` workflow to preserve affected capability files in their cleaned state and the target and affected sidecar records while returning to the configured default branch. Preserve independent destination content and ensure removed pending sections are not restored. Retain the target selection, sidecar links, pause records and registry entries until the switch and restoration succeed. If either fails, retain the recovery snapshot and identifying records, report the remaining work and stop.
5. After any required checkout update succeeds, preserve every affected sidecar's story and existing plans, including files held only in the change's saved work. Reset each affected sidecar to `defined` with all lifecycle progress reset, including `first_build_at`, activation, delivery, verification, review and status progress fields; preserve its identity, story and plan files exactly as they are. Remove its link to the cancelled change and its pause record, and remove it from the active sidecar registry. It must be available for independent activation. Preserve separately developed sidecars and unrelated changes. Remove the target from matching active dependency and sidecar relationships and clear its matching `current-change` selection. Remove the exact change-owned stash or protected ref and dedicated change branch when present; delete only the identified change branch, including its unmerged commits as part of the requested cancellation. Retain any existing target pause record through these operations. Preserve unrelated refs and branches. If a cleanup operation fails, report the remaining state and leave the record unarchived; do not silently skip required cleanup.
6. Once the related capability sections, work, links, stash and branch have been cleaned up, write `cancelled`, `updated_at` and `cancelled_at` durably. If the status is already `cancelled`, preserve the original cancellation timestamp and continue any unfinished cleanup. Then remove the temporary snapshot and any associated `.paused.json` files, leave the cancelled change in the active collection for `sync` to archive after cleanup succeeds, and retain its session association for `session clean`. On retry, inspect the remaining state before continuing cleanup. Leave individual change lock files in place for `sync` cleanup. Release locks before user decisions and reacquire and reread afterward. Reconcile the cancellation milestone when enabled. Report any open pull request or already-published work without claiming that deleting a local branch undoes it.

## Boundaries

- Do not infer sidecars or change relationships beyond explicit declarations. A missing declaration in the other direction is tolerated.
- Do not change a record that does not explicitly depend on the target or contain an exact concurrent-delivery relationship with it.
- Do not create a pull request, tracker item, delivery event, completion record, summary, or background watcher.
- Do not claim that cancellation undoes an existing commit, branch, pull request, merge, or published work.
- Archived cancelled records are immutable. Read-only workflows may explain them by name; lifecycle work requires a new change when later work is needed.

## Next

- No lifecycle action remains for the cancelled record.
- No related local cleanup remains.
