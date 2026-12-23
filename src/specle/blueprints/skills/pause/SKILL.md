---
specle_managed: true
specle_version: "1.1.0"
name: pause
specle_group: Integration
description: >-
  Suspend selected normal work for later recovery without changing its lifecycle status.
usage: >-
  Use to pause the selected change and its materially started sidecars, or a standalone active sidecar.
---

# Pause a change

Use the `control-directory` workflow before accessing Specle records.

Suspend selected normal work or a standalone active sidecar for later recovery. Suspension is an ignored per-change `.paused.json` marker; it never changes `status.json`, creates delivery evidence, or completes work. A valid marker makes `activate` the next action.

Before pausing, check the reservation of every change whose record will be changed under `.agents/policies/reservation.md`. Retain each `.reservation.json` when pausing; do not remove or transfer ownership as a side effect of suspension.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Before checking and writing or clearing the current-change selector, acquire the exclusive changes collection lock with `specle lock --changes` and any other required resources as one set. Reread the selector after acquisition and keep the lock through the selector update. Release before user decisions or long-running work; reacquire and revalidate before changing it.

Lock the target and all affected sidecar changes for bounded pause record, registry-related change and relationship updates; release before decisions and long Git operations. Use the `operation-locks` workflow.

## Standalone sidecar

If a spike is selected, stop without pausing a sidecar, switching branches or changing either selection. A spike and active sidecars cannot be paused together.

When no primary change is selected and exactly one sidecar is registered, pause that sidecar as the sole work item. Check and retain its reservation, capture its complete status as `saved_status`, identify and preserve its work using the same protected-ref and conflict rules as a primary change, and publish its own `.paused.json` with its existing lifecycle status and its own branch, base, head and protected ref or null. Do not set `change` or a sidecar list. After the record is established, clear the matching local sidecar registration, return the worktree to the configured default branch and retain its session association for `session clean`. Preserve the reservation and report any incomplete cleanup. A later activation resumes that sidecar using its own pause record.

## Workflow

For a docs sidecar associated with a paused change, capture its `requirements.md` as `restart_requirements` in its own pause record alongside `restart_spec`. If `acceptance.md` exists, capture it as `restart_acceptance` too. Preserve these through recovery so an independently reactivated docs sidecar retains its requirements and acceptance scenarios.

1. Unless following the standalone sidecar procedure above, require `.specle/current-change` to name one active, unarchived primary change, regardless of its recorded lifecycle status. Reject spikes, an absent or stale selector, an already suspended record, and a named or alternate target without mutating anything. A `docs` sidecar follows the same standalone or parent-associated pause rules as other sidecars.
2. This workflow is supported only in the primary worktree that owns the configured default branch. Alternate worktrees are unsupported, and this workflow does not detect them.
3. Re-read the selected record, `.specle/current-sidecars`, and each locally registered sidecar. The registry is the sole authority for locally active sidecars. Remove every registered sidecar without its own numeric `first_build_at` from the local registry; it remains available for independent activation. Form the paused parent-and-sidecar set from the parent plus every remaining registered sidecar with numeric `first_build_at`. Do not inspect relationship metadata to add, exclude, or unlink a sidecar. Stop for user-directed repair only when a registered record or its started evidence is inconsistent.
4. Before preserving any files, capture the change's complete status as `saved_status` and each started sidecar's complete status as `saved_status` and its `story.md` as `restart_spec` for that sidecar's own marker. Preserve its problem description, expected behaviour, and user-supplied context; on fresh activation revisit implementation-derived analysis and evidence rather than treating it as completed work. This is local recovery data for that sidecar only, not code attribution or another ref. Inspect every staged, unstaged, and untracked worktree entry before mutation. If parent-and-sidecar work cannot be separated from unrelated content, stop and present the concrete paths. A clean worktree is a valid no-stash pause. When preservation is needed and authorised by this workflow, create an exact protected ref owned by the parent marker; never use an anonymous or ordinal stash and never discard, reset, clean, force-switch, or silently select other content.
5. Record current primary-worktree identity (`worktree`), branch, head, base (`pause_base`), unchanged lifecycle status, recovery `phase`, and `stash_ref` in randomly named `*.tmp` files in each destination change directory. The change marker records its captured `saved_status`, its paused sidecars in `sidecars` and an exact protected ref or `null`; every associated sidecar marker names only that parent in `change`, records `stash_ref: null`, and contains its own captured `saved_status` and `restart_spec`. The change marker begins with an empty `detached_sidecars` list. Associated sidecars do not record siblings. If preservation removed an untracked change directory, recreate its directory for the ignored marker without restoring its files. Write all temporary files before publishing any final pause record. Atomically rename each temporary file to `.paused.json` only once its represented facts and `stash_ref` exist. Treat these as internal Specle management data; report malformed or stale recovery facts for user-directed repair rather than silently substituting another branch, ref, or sidecar.
6. After every parent-and-sidecar marker is published, clear `.specle/current-change` and clear `.specle/current-sidecars`. Return only the primary worktree to the configured default branch without reset or force operations. Do not alter member `status.json`; the marker is the sole paused-state indicator. If an operation fails, preserve the concrete marker/ref state and report the recovery point.

7. After a successful pause, retain the session association for `session clean` and preserve the reservation.

## Boundaries

- Pause is available for an active, unarchived change at any recorded status, including before Build and during unfinished finalisation. No protected ref is required for a clean pause.
- A paused parent-and-sidecar set is restored only through `activate` after complete recovery. Do not partially restore members.

## Next

- Run `activate <parent>` in the primary default-branch worktree to recover its paused sidecars and continue its unchanged lifecycle route.
