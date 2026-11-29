# Add Specle sync

## Problem

Delivering one unit of work intentionally excludes unrelated specs, so locally created or revised specs and cancellations can accumulate outside shared Git history. Those records need a focused delivery operation of their own.

## Goal

Add a `specle sync` CLI command that shows pending additions, revisions, cancellations and archive moves under `.specle/specs/` and `.specle/archive/`, commits only those records, and delivers them through the configured project delivery model. Require no selected active spec and no active sidecars in the current worktree before synchronising. Provide `specle sync --dry-run` to list what would be committed and delivered, including any push, without changing local or remote state. The dry run remains usable with active work and identifies changes relevant to a specified spec.

Preserve unrelated staged, unstaged and untracked work, including when a spec moves to the archive. Report an unsafe or unsupported delivery situation rather than silently including or discarding unrelated work. Do not include worktree-local selectors, sidecar registries or context in the inventory commit, and do not activate or complete a spec as a consequence of syncing.

## Activation integration

Update `activate` to take account of uncommitted inventory changes for the spec being activated, using the sync dry-run information as a signal. Initially this applies to spikes and the existing planned check that a spike definition is committed and on the configured main branch before isolated worktree activation; if that prerequisite is unmet, ask the user whether to continue. The design should support future worktree activation for other kinds without implementing that broader capability now.

The active `allow-define-spike` change owns the spike investigation and worktree activation behaviour. Coordinate with its implementation if already present; do not create a competing activation workflow.

## Context and boundaries

This is a CLI command rather than an agent skill. It may use a standard `SpecRecord` loader if `refactor-change-record` has already introduced one, but that future work is not a dependency. `add-specle-reconcile` addresses diagnosis and recovery of individual inconsistent records; this change delivers pending inventory changes. The representation of project delivery configuration available to a CLI and the exact interaction for preview and delivery remain design questions; established project policy and explicit user authorisation must be respected.

## Verification

Use disposable Git repositories to exercise inventory changes, archive moves, active-work guards, side-effect-free dry runs, spike activation awareness, delivery selection and preservation of unrelated work. Run the project quality gates.
