---
specle_managed: true
specle_version: "1.0.0"
name: tasks
specle_group: Planning
description: >-
  Generate task plans from normal changes and designs.
usage: >-
  Use after normal requirements and any necessary design exist to create or reconcile an ordered TDD task plan; do not infer completed work from a diff.
lifecycle:
  accepts:
    - defined
    - planned
    - estimated
    - designed
  transitions:
    - from: planned
      to: planned
      next: distil
    - from: estimated
      to: planned
      next: distil
    - from: designed
      to: planned
      next: distil
  routes:
    - statuses:
        - estimated
        - designed
      kinds:
        - feature
        - tooling
        - chore
      when:
        - selected
        - estimate-present
        - design-ready
        - tasks-present
      priority: 45
    - statuses:
        - estimated
        - designed
        - planned
      kinds:
        - feature
        - tooling
        - chore
      when:
        - selected
        - estimate-present
        - design-ready
        - tasks-missing
      priority: 40
---

# Generate implementation tasks

Use the `control-directory` workflow before accessing Specle records.

Produce a `tasks.md` of atomic, independently verifiable, test-first tasks for a normal change,
matching the existing `tasks.md` files in `.specle/changes/`.

## Short operation locks

Lock the target change for bounded plan and status reads or updates. Use the `operation-locks` workflow.

## Change independence

Apply the change-independence rules in the lifecycle policy. Make any permitted dependency visible in the affected tasks and change artifacts.

## Workflow

Use the `target` workflow with the eligibility and selection rules below.

Apply the lifecycle policy when recording a transition. A selected normal change recorded as `planned` may return to this skill only when its task plan is missing or invalid; retain existing work and do not infer completion.

1. Read `.specle/current-change` when present and the target `status.json` to locate the selected change. A named unselected normal change is also valid for explicit planning; it must remain unselected.
2. Require and read `requirements.md`, `story.md`, and `estimate.md`; read `acceptance.md` when present. For M/L/XL work require and read `design.md` for architecture and dependency ordering; S-sized work may proceed without design.
   Read applicable authoritative `.agents/project/` documents for project constraints that the
   implementation tasks must preserve.
3. Inspect relevant repository changes before planning: use `git status --short`, staged and unstaged diffs, and recent commits for the code affected by the change. Account for relevant existing implementation or partial work, but ignore unrelated changes.
4. Write or reconcile `tasks.md` in the change folder:
   - Checkbox format: `- [ ] N. <task>` with nested `- [ ] N.M` subtasks.
   - **TDD**: each implementation slice is "add tests" then "implement", never implementation first.
   - Logical ordering (data/records → processor → report/output → CLI wiring).
   - Note the files each task touches.
   - Do not mark a task complete solely because a diff or existing code appears to satisfy it; reconcile that evidence into the plan and leave completion to `build` and `verify`.
5. When a valid task plan already exists, reconcile it without resetting completed tasks or discarding work. For a selected target, update its `status.json` with the actual completed and total top-level task counts, set its status to `planned` according to `lifecycle.md`, and write `updated_at` as current Unix seconds. For a named unselected target, write only its task plan and retain `status: "defined"`.

Tasks must be atomic and independently verifiable — one behaviour per cycle.

## Next

When invoked by `distil` for preparation only, return to `distil` after this stage without automatically invoking another skill.

After recording a complete plan for the selected target, read `.agents/project/automation.md`. In `decision-gated` mode, invoke `distil <change-name>`, then `build <change-name>`; otherwise report it and wait. For a named unselected target, stop and report `activate <change-name>`.

- `distil` — prepare the capability proposal before build.
- `verify` — confirm the tasks cover every acceptance criterion.
