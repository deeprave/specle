# Add Specle sync

## Problem

Delivering one unit of work intentionally excludes unrelated specs, so locally created or revised specs and cancellations can accumulate outside shared Git history. Those records need a focused delivery operation of their own.

## Goal

Add a `specle sync` CLI command that shows pending additions, revisions, cancellations and archive moves under `.specle/specs/` and `.specle/archive/`, commits only those records, and delivers them through the configured project delivery model. Require no selected active spec and no active sidecars in the current worktree before synchronising. Provide `specle sync --dry-run` to list what would be committed and delivered, including any push, without changing local or remote state. The dry run remains usable with active work and identifies changes relevant to a specified spec.

Preserve unrelated staged, unstaged and untracked work, including when a spec moves to the archive. Report an unsafe or unsupported delivery situation rather than silently including or discarding unrelated work. Do not include worktree-local selectors, sidecar registries or context in the inventory commit, and do not activate or complete a spec as a consequence of syncing.

Treat all changes in the two inventory directories as file changes, independent of spec names, kinds and statuses. A cancellation is an archive move and record update, not a separate classification. The selected-spec and active-sidecar guards still apply.

Begin sync delivery only from the configured default branch. Refuse delivery from any other branch; dry-run previews remain read-only and available.

Use the configured Git remote's first effective push URL to identify the PR repository. For PR delivery, record its credential-free identity, the remote name, sync branch and PR details in ignored worktree-local `.specle/sync.json`; do not copy credentials. Remain on the sync branch after opening the PR. `specle sync --check` requires no selected spec or active sidecars, reports the PR state and, after merge, resolves the remote's push URL, verifies the repository identity, updates the local default branch and removes the record only once finalisation succeeds. Local and shared delivery finalise immediately after their merge or push. Return to the default branch and preserve existing work, using stash and restore when needed for branch switching.

If the PR closes without merging, remove the local sync record without auditing the closure. Use the shared atomic replacement helper for the PR record and runtime ignore file. If writing the record fails after PR creation, surface the error and traceback; recovery is manual. Failures before PR tracking exists also require manual recovery; there is no `sync --resume` workflow.

For actual sync and sync check, remove and report sidecar registry entries whose corresponding spec directory no longer exists; remaining entries block sync. Dry runs are read-only. Cancellation and any workflow moving a sidecar out of the active spec directory clean up its matching selector and registry entry.

## Activation integration

Update `activate` to take account of uncommitted inventory changes for the spec being activated, using the sync dry-run information as a signal. Initially this applies to spikes and the existing planned check that a spike definition is committed and on the configured main branch before isolated worktree activation; if that prerequisite is unmet, ask the user whether to continue. The design should support future worktree activation for other kinds without implementing that broader capability now.

The active `allow-define-spike` change owns the spike investigation and worktree activation behaviour. Coordinate with its implementation if already present; do not create a competing activation workflow.

## Context and boundaries

This is a CLI command rather than an agent skill. It may use a standard `SpecRecord` loader if `refactor-change-record` has already introduced one, but that future work is not a dependency. `add-specle-reconcile` addresses diagnosis and recovery of individual inconsistent records; this change delivers pending inventory changes. Use `.agents/project/delivery.json` for the machine-readable delivery model and target. Update `onboard` to create and refresh that file from confirmed project choices; retain `delivery.md` for human-facing conventions. The supported models are `upstream-branch`, `upstream-shared`, `local` and `local-branch`, with an optional upstream push for local-branch delivery. Established project policy and explicit user authorisation must be respected.

## Verification

Use disposable Git repositories to exercise inventory changes, archive moves, active-work guards, side-effect-free dry runs, spike activation awareness, delivery selection and preservation of unrelated work. Run the project quality gates.
