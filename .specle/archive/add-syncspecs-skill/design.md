# Design: Backend-neutral spec inventory synchronization

## Overview

Move inventory synchronization to a managed `syncspecs` skill. The agent uses Git to inspect and deliver `.specle/specs/` and `.specle/archive/`; project delivery configuration and policy select the target, remote and any external change-request integration. Remove the `specle sync` CLI dispatch and command-specific implementation; retain unrelated shared utilities and ignore handling used elsewhere.

## Skill interface and preflight

Support normal delivery, a read-only preview optionally scoped to a named spec, and a later check of a recorded change request. The invocation syntax is expressed in agent-neutral skill instructions rather than as a new executable. `activate` requests the named preview for spike activation, using it only as a signal and retaining its separate committed-target and clean-worktree checks.

For preview, inspect staged, unstaged and untracked changes under both inventory directories, including both sides of renames and archive moves, with no Git-index refresh, file writes or remote operations; allow active work. For delivery, require the configured default branch, no selected spec and no registered active sidecars. For delivery and check, check for a selected spec first and stop before any sidecar registry cleanup if one is selected. Preserve the current treatment of missing sidecar registrations: report and remove them only for actual delivery and check, never for preview. Refuse unresolved inventory conflicts and overlapping staged/unstaged changes to the same inventory path rather than silently choosing content.

## Git scope and delivery

Report the inventory paths and actions first. Respect explicitly configured authority before external writes. Use Git scoped staging and a scoped commit so only changes under `.specle/specs/` and `.specle/archive/` enter the commit; preserve all unrelated staged, unstaged and untracked work. Verify the commit's scoped paths and stop on failure. Never copy selectors, registries, context or non-inventory paths into the inventory commit.

Local-only commits on the configured default branch. Direct shared-upstream commits there and pushes the configured remote. Local-branch creates a unique `sync/` branch from the configured default, commits the inventory, switches back and merges locally; push the default only when policy requires. Upstream-branch creates and pushes the unique branch and uses the configured project integration to open a change request, immediately write the tracking record, then request auto-merge when supported and policy permits. Retain the tracking record if the auto-merge request fails, and retain the branch until finalization. Do not assume a particular platform, CLI or API; if project policy cannot establish an operation, report the exact missing integration and stop before the affected operation.

For branch switches and finalization, preserve unrelated work using the existing sync stash-and-restore approach only when required. Preserve staged state, report failed restoration and retain recoverable work. Do not overwrite, discard, or silently include unrelated work; stop when a safe transition cannot be established. Use the configured Git remote as named, without interpreting or auditing multiple push URLs.

## Pending delivery and recovery

Only a pending change request uses ignored `.specle/sync.json`: record a credential-free change-request reference, sync branch, configured remote and target, and any backend-neutral identity required by the selected policy. Write the tracking record and ignore rule atomically using the project's existing mechanisms where applicable. Preserve the existing record's useful identity semantics without requiring migration or a schema version bump.

A check requires no selected spec or active sidecar and may run on the recorded sync branch. Obtain the request state through the configured project integration. While open, report it and retain the record. If closed without merging, remove the record without additional audit. If merged, preserve unrelated work, switch to the configured default branch, synchronize it using the configured remote and policy, restore work, and remove the record only after finalization succeeds. Report failures and leave recovery information available; do not invent an automatic recovery journal or a separate resume command.

## Integration and output

Register `syncspecs` as a managed skill and in any authoritative managed-skill enumeration. Update installed and blueprint guidance, CLI help and README, project policies as needed, and spike activation's named preview; retain existing lifecycle and schema conventions. Ensure no removed CLI invocation remains in active guidance. Surface missing delivery configuration, pending state and Git/integration errors clearly; report unchanged inventory without creating a commit. Do not include credentials in local delivery records or output.

## Verification

Exercise representative Git outcomes in disposable repositories, including new and changed files, archive moves, scoped commits with unrelated staged/unstaged/untracked changes, preview and named-spec selection, active-work and branch guards, and local/direct/branch delivery. Use a controlled project-selected integration or real agent trial for remote request and check behavior rather than hard-coding an implementation for one provider. Verify spike activation's preview handoff, managed-skill inventory and index, and all project quality gates. Tests should establish outcomes rather than assert wording or the nonexistence of retired CLI features.
