---
specle_managed: true
specle_version: "1.1.0"
name: sync
specle_group: Coordination
description: >-
  Synchronise pending Specle inventory records through the configured delivery model.
usage: >-
  Use to preview, deliver or check changes in the Specle changes and archive without including other work.
---

# Synchronise Specle inventory

Use the `control-directory` workflow before accessing Specle records.

Deliver additions, changes, deletions and archive moves under `.specle/changes/`, `.specle/archive/` and `.specle/capability/`. Synchronise whole change directories, preserving any user-owned `references/` material without interpreting or reconstructing it. Do not select or activate a change. In Deliver mode, also finalise eligible merged PR deliveries as described below.

Use `specle paths` to identify the control directory. If it is not inside a Git repository, preview reports the local inventory and eligible archival without mutation. In Deliver mode, perform eligible archival locally and clean up its obsolete change locks as described below; report that there is no Git delivery and stop before Git-specific steps. Otherwise run inventory Git operations in the Git repository containing it, using the actual repository-relative paths to its changes, archive and capability directories. Inspect the invoking worktree’s own selectors. Read `.agents/policies/{lifecycle,delivery}.md`, project delivery policy and `.agents/project/delivery.json`. The project determines the delivery model, target branch, optional remote, branch prefix, change-request integration and authority for external writes. If a required setting or operation is unavailable, report it and stop before the affected action. Git is the common interface; do not assume a hosting provider or particular client.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Use `--changes --archive --capability` for a bounded preview or preflight inventory snapshot, releasing before reporting or user decisions. Reacquire all three for the inventory commit and obsolete change-lock cleanup as described below. Use the `operation-locks` workflow.

## Modes

- **Preview:** list pending inventory paths and the delivery actions that would apply, without writing files, changing Git state or calling remote services. An optional change name limits the listing to that change under `.specle/changes/` and `.specle/archive/`; do not infer a capability filename from the change name. Preview remains available while work is active. Report blockers without changing them.
- **Deliver:** use the delivery procedure below. The user’s request and project delivery policy govern authority for each operation.
- **Check:** inspect the change request in `.specle/sync.json`, then finalize if merged or clear the record if closed without merge. Check may run on the recorded sync branch. Never treat an open request as merged.

## Separate control checkout

For a separate control checkout, follow the configured delivery model, including its starting-branch requirements. If the model requires starting on the default branch and delivering through a branch and PR, do so. Do not add a separate branch restriction merely because this is a control checkout. Preserve unrelated work and obey the model’s external-authority requirements.

## Inspect and preflight

1. Inspect all three inventory directories using Git status with untracked files included and index refresh disabled, retaining both sides of renames. Preview each relevant addition, modification, deletion or archive move, including completed changes awaiting archival; show the configured delivery actions. In Deliver mode, check pending PR finalisations as described below before concluding there is no work. If no inventory changes or terminal changes awaiting archival remain afterward, report that and do not create a commit.
2. For delivery or check, first inspect `.specle/current-change` and stop immediately if a change is selected, before inspecting or modifying `.specle/current-sidecars`. Then inspect the sidecar registry; no active sidecar is allowed. Validate sidecar names according to lifecycle policy. Remove and report entries whose change directory no longer exists, preserving other entries; remaining entries block the operation. Preview reports these conditions without changing the registry.
3. For delivery, apply the configured model’s starting-branch requirement. When it requires the configured default branch, including for a branch-and-PR delivery that starts there, require that branch to be checked out. Check may run on the recorded sync branch. Reject unresolved inventory conflicts and paths with both staged and unstaged inventory changes; do not silently choose a version. Preserve unrelated staged, unstaged and untracked files. If a pending request is already recorded, check it before creating another.
4. Confirm the entire selected change set is inside `.specle/changes/`, `.specle/archive/` and `.specle/capability/`. Never stage, commit or include `.specle/current-change`, `.specle/current-sidecars`, `.specle/context.json` or other paths. A cancellation remains eligible independently of `.completed.json`.

## Finalise merged deliveries

In Deliver mode after the selection and sidecar preflight, inspect active changes with pending capability sections and recorded current or previous delivery evidence. When an earlier delivery reached the configured default branch while follow-up remains active, check the change reservation and use the `capability-merge` workflow in reconcile mode for only the evidenced delivered effects. Preserve the follow-up status, intent, branch, selection, session and undelivered sections; do not mark it complete or archive it. If reservation authority or delivery evidence is unavailable, preserve the work and report the obstruction. Retain the existing local selection and sidecar preflight.

Then discover unarchived `complete` changes without `.completed.json` and with recorded branch-and-PR delivery. Inspect each recorded PR using the configured integration; do not assume that a missing completion file proves a merge. Skip records with a pending follow-up intent or active follow-up work, preserving their delivery evidence. Report a closed, unmerged PR as closed without merge, not as a request that can still merge. For a merged PR, invoke `complete <change-name>` without selecting it to perform its remaining finalisation, including the `capability-merge` workflow after delivery reaches the default branch; a merge into an intermediate PR branch is not final delivery until the required chain reaches the configured final target. Leave open or unverified deliveries pending and report inaccessible integrations or failed finalisation. When one or more deliveries have reached the configured final target, fetch and fast-forward local main when possible, respecting worktree ownership and preserving unrelated work. Then reassess inventory and archive eligibility. If no record changes need delivery, skip the commit and change request. Preview makes no remote calls and Check continues to handle the recorded sync request.

## Archive completed changes

Archival is performed by `sync`, not by `complete`. Preview reports eligible terminal changes without changing them. For delivery, identify cancelled changes and completed changes with `.completed.json` eligible for archival; leave a completed change without that file active for `complete` to retry. Preserve the ignored `.completed.json` when moving its change directory. Do not inspect or verify final delivery here. For eligible changes, under the changes and archive collection locks and the affected change locks, reread their state, preserve complete change directories and references, perform required dependency and relationship cleanup, and move them into the resolved archive directory. Preserve terminal timestamps and record an archival timestamp when needed. Apply the reservation policy before changing each affected change and release or remove reservations only at their applicable successful completion boundary. Report failures and retain the affected records for a later attempt. Include the resulting inventory changes in the normal scoped synchronisation.

After successfully archiving changes, release the entire archive lock set, including individual change locks. Reacquire exclusive `--changes --archive` collection locks without individual names, then reread each archived and active path. For each successfully archived change whose archive exists and active directory is still absent, remove its obsolete `<name>.lock` from the changes collection. Keep the lock if the change has reappeared. Report cleanup failures and retain any remaining lock for a later retry; never undo an archive because cleanup failed. Release the collection locks promptly. This cleanup also applies when there is no Git repository.

## Collection locking and cleanup

After any necessary user decisions and before inspecting the inventory for a commit, acquire `specle lock --changes --archive --capability` with a duration suitable for the local operation. Reread the inventory and recheck preconditions while locked; stage and commit the selected inventory while holding these locks. Under the same locks, remove `.specle/changes/<name>.lock` only when `.specle/changes/<name>/` no longer exists, and report cleanup errors. Never remove collection `.lock` files. Release locks promptly on success or failure and before waiting for user decisions or external delivery. If locks expire or the required set changes, release and reacquire the entire set, then reread before continuing.

## Deliver

For branch delivery, create a fresh `<prefix>/specle-sync-<compact-uuid>` branch from the configured delivery target according to the delivery model; use the configured prefix or `sync` by default. When the model requires starting on the configured default branch, first require that branch to be checked out. Do not overwrite an existing branch. For direct delivery, follow the configured model and its branch requirements. Use the concrete pending paths identified by Git for scoped staging and commit, including tracked deletions and both sides of moves. Do not pass an empty, untracked inventory directory as a Git path argument. Preserve path boundaries when handling names. Preserve unrelated staged changes; do not use a blanket commit. Check the resulting commit's paths and stop if the scoped commit or branch switch fails.

- **Local:** commit directly according to the configured model and its branch requirements.
- **Local branch:** commit on the sync branch, return to the configured default branch and merge the sync branch. Push the default only when project policy requires it.
- **Shared upstream:** commit and push to the configured delivery target according to the model, making any required target transition safely.
- **Shared upstream with branch and change request:** push the sync branch to the configured remote and use the project-selected integration to create the change request. Immediately write `.specle/sync.json` as described below, before requesting auto-merge. Then request auto-merge when supported and permitted by policy, using the configured merge method or `merge` by default. If the auto-merge request fails, report the failure and retain the tracking record and sync branch for a later check. Keep the sync branch checked out until the request is finalized.

For branch switches and finalization, preserve unrelated work. Attempt the switch, merge or synchronization with unrelated work in place; do not stash proactively. If Git refuses because unrelated local work would be overwritten, and no merge is in progress, record the current stash reference and use `git stash push --include-untracked` with a descriptive message. Identify the new stash, retry the blocked operation, then restore that specific stash with its index state. Drop it only after a successful restore. Never discard work or overwrite another stash. If a merge has entered a conflict state, or if a switch, merge, push or restoration otherwise fails, report the state and retain recoverable work, including the stash, for manual handling.

## Track and check a change request

For an opened change request only, write `.specle/sync.json` atomically as ignored worktree-local state. Record the configured target and remote, sync branch, and credential-free request reference and identity needed by the configured integration. Preserve any existing ignore rules and ensure this file is ignored. If recording fails after the request is created, report the error and the request and branch for manual recovery; do not claim tracking succeeded.

On check, read the recorded identity and ask the project-selected integration for its state. An open request retains its record and branch. A closed, unmerged request removes the record without auditing its closure. A merged request returns to the configured default branch when required by the delivery model, synchronizes the configured target according to policy, restores unrelated work, and removes the record only after successful finalization. Report an error and retain the record if finalization fails. Do not create another request, invent a resume protocol, or inspect multiple push URLs.

## Output

Report the preview or delivery scope, relevant branch and request reference, and whether synchronization is complete or awaiting a request. When a request is open, clearly tell the user to invoke `sync check` after it merges to finalize synchronization and restore the appropriate checkout branch. Report errors and manual recovery details when applicable. Do not assume or prescribe a backend-specific command or terminology.
