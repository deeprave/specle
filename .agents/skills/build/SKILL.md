---
specle_managed: true
specle_version: "1.1.0"
name: build
specle_group: Implementation
description: >-
  Implement active Specle tasks with TDD.
usage: >-
  Use for active change, release, docs, bugfix, or refactor work; implement its applicable plan or requirements and continue to verification.
lifecycle:
  accepts:
    - defined
    - planned
    - distilled
    - building
    - review-findings
  transitions:
    - from:
        status: defined
        kind: docs
      to:
        status: building
        kind: docs
      next: build
    - from:
        status: defined
        kind: release
      to:
        status: building
        kind: release
      next: build
    - from:
        status: planned
        kind: docs
      to:
        status: building
        kind: docs
      next: build
    - from:
        status: planned
        kind: release
      to:
        status: building
        kind: release
      next: build
    - from: distilled
      to: building
      next: build
    - from: building
      to: building
      next: verify
    - from: review-findings
      to: building
      next: verify
  routes:
    - statuses:
        - defined
        - planned
      kinds:
        - docs
        - release
      when:
        - selected
      priority: 15
    - statuses:
        - distilled
      kinds:
        - feature
        - tooling
        - chore
        - docs
        - release
        - bugfix
        - refactor
      when:
        - selected
      priority: 50
    - statuses:
        - building
      kinds:
        - feature
        - tooling
        - chore
        - docs
        - release
        - bugfix
        - refactor
      when:
        - tasks-incomplete
      priority: 50
---

# Build change tasks

Use the `control-directory` workflow before accessing Specle records.

Work through the target change’s tasks one at a time, keeping its tracking files in sync. Apply test-first bugfix work and behaviour-preserving refactor safeguards.

## Short operation locks

Lock the target and affected related changes for each bounded lifecycle, task or relationship update; use `--capability` while snapshotting capability records. Never hold these locks during implementation or tests. Use the `operation-locks` workflow.

## Workflow

Use the `release-configuration` workflow for a release.

For selected `release` work and explicitly named `docs` sidecar work, the following kind-specific rules take precedence over normal-change preparation and task-plan requirements. A release requires its story, minimal requirements and release task plan, but does not require a capability proposal or distillation. A docs sidecar requires its story and requirements, but does not require a detailed task plan. Before starting named docs work, enforce sidecar limits and register it without changing `current-change`. From `defined`, `planned`, or `distilled`, apply first-Build alignment, then record `building`, `first_build_at`, and stale verification and review. On a docs sidecar's first Build, create any applicable parent relationship as for other sidecars. Implement release tasks or the user's documentation requirements; track actual progress without inventing a detailed docs task plan. On completion invoke named `verify`. On corrective entry preserve existing first-Build and delivery evidence.

Before starting or resuming implementation on a docs sidecar, acquire its operation lock, reread its status, clear `progress.build_complete`, and mark verification and review evidence `stale` with an updated timestamp. Release the lock before changing implementation. This ends any prior verification hand-off even if Build is interrupted before work is complete. After the documentation work is complete, if it affects capabilities use the `capability-merge` workflow in stage mode before the verification hand-off. Then acquire the lock, reread the record, set `progress.build_complete` to `true` and update `updated_at`; release the lock before invoking `verify`. If no implementation is needed and Build is handing off directly to verification, preserve the evidence and invoke `verify` instead.

Before registering or building any sidecar, check the local selector under the selector and affected-change locks. If a spike is selected, stop without changing the sidecar or registry; preserve both existing work items.

Use the `milestones` workflow for any lifecycle milestone recorded by this skill.

Apply the lifecycle policy when recording a transition.

1. Read `.specle/current-change` when present, the selected target's `status.json`, `.agents/policies/lifecycle.md`, applicable `.agents/steering/` overrides, and the relevant authoritative `.agents/project/` documents. Default to the selected normal change. A named non-selected committed normal target, bugfix, or refactor is permitted only when explicitly requested; update only that target and preserve the local selection. For an abbreviated target, require its kind-specific `story.md` and `tasks.md`; a pre-Build sidecar does not require a relationship to the selected normal change. Reject archived targets: archival records are immutable and cannot be built.
2. Run a lifecycle preflight before reading or changing `tasks.md`:
   - `defined` — advise `activate <change-name>` for abbreviated work or `estimate` for normal work.
   - `estimated` — stop and advise `tasks` for S-sized work or `design` for M/L/XL work.
   - `designed` — stop and advise `tasks`.
   - `planned` — invoke `distil` first and continue only after it records `distilled`; preserve the existing selection.
   - `distilled` — continue when a valid task plan exists, even if all tasks are checked.
   - `building` or `review-findings` — continue when `tasks.md` exists and has an uncompleted task.
   - `verified` — stop and advise `review`.
   - `complete` — stop and report that no build work remains.
   - Any missing, inconsistent, or unrecognised lifecycle state — stop and report the status-record defect.
     If `review-findings` has no uncompleted task, advise `triage` so the reviewed decisions
     can be routed and recorded. If `building` has no uncompleted task, proceed to `verify`. For `distilled` with a valid completed task plan, apply the first Build entry alignment rule below, transition the record to `building`, then invoke `verify`; do not infer verification from checked boxes.
3. Inspect `first_build_at` before any implementation, task completion or lifecycle change. An absent field denotes first Build entry; never infer prior entry from status, tasks or review history. A present value must be numeric Unix seconds and not a boolean; otherwise report a status-record defect and stop. A valid numeric `first_build_at` denotes prior Build, including corrective re-entry after triage, resolve and revision: preserve it and continue the revised tasks without repeating the ordinary alignment confirmation. Material decisions still require user direction.

   On first Build entry for a normal change or sidecar, read its applicable specification and task artifacts, then present a concise alignment summary: intended outcome, scope and non-goals, acceptance direction, planned tasks, and material assumptions or limits. Consult the portable and project automation policies. Require the user's explicit confirmation before implementation unless a complete decision-gated policy sets pre-build confirmation to `not required`. Always present the summary. If the user corrects it, stop for revision rather than commencing the build.
4. For an explicitly named bugfix or refactor, first enforce the lifecycle policy sidecar limit before any status or registry mutation. Then check the first-activation milestone guidance in `.agents/policies/context.md` immediately before commencing it. If `activated_at` is null, set it and `updated_at` to current Unix seconds in the sidecar status; retain an existing timestamp. After the durable update, reconcile its activation milestone without duplicating a prior activation. Register its name idempotently in the worktree-local sidecar registry under lifecycle policy before implementation. Preserve other entries and the normal selection; if registry validation or update fails, report it and stop. Read `tasks.md`; find the first uncompleted task (`- [ ]`).
5. Before implementation, consult the current `.specle/capability/` records relevant to the planned work and its design decisions. Treat content before a capability addendum as confirmed and its per-change pending sections as implemented but not yet confirmed work.
6. Immediately after any required alignment and before implementation, transition a `distilled` target to `building` and set `first_build_at` to the current Unix second if absent; preserve an existing numeric value. If this is a registered sidecar and a primary change is selected, create the applicable reciprocal historical delivery link as a recoverable operation at this first-Build transition. Update `updated_at` and mark prior verification and review evidence stale. A parent Build does not start or set this field on a sidecar.
7. For each task, in order:
   a. For a bugfix, reproduce the defect and write a failing regression test before the fix. For a refactor, establish its baseline and behaviour-preserving invariants before restructuring; retain equivalent coverage. For normal changes, use test-first development.
   b. Implement the task without speculative changes or intentional behaviour changes for refactors.
   c. Run the focused test and any project checks needed to keep the change safe.
   d. When the implemented task affects capabilities, use the `capability-merge` workflow in stage mode to reflect the work actually implemented. Preserve confirmed content and other changes' pending sections; report any ambiguity instead of inventing an update.
   e. Mark the task complete: change `- [ ]` to `- [x]` in `tasks.md`.
   f. Preserve `first_build_at` and update the target `status.json` with the current progress, `building` status, and Unix-second `updated_at`. Invalidate prior verification and review evidence as `stale` when this task changes implementation.

## Critical

- Do not implement, create tasks, or change lifecycle state when the preflight says another skill
  is required.
- Always update `tasks.md` and the target `status.json` after each task.
- Use the project's documented command runner and non-interactive flags.
- Never delete the `.agents/` folder or its contents.

## Next

After all tasks complete, read `.agents/project/automation.md`. In `decision-gated` mode, invoke `verify <change-name>`; otherwise report it and wait.

- When all tasks are complete: use `verify <change-name>` to confirm the implementation against the change.
- Use `review` for a quality pass on the diff.
