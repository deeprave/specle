---
specle_managed: true
specle_version: "1.0.0"
name: distil
specle_group: Planning
description: >-
  Derive a change's proposed capability changes from its planning documents.
usage: >-
  Use after applicable planning reaches planned to prepare capability changes before build.
lifecycle:
  accepts:
    - defined
    - estimated
    - designed
    - planned
    - distilled
  transitions:
    - from: planned
      to: distilled
      next: build
  routes:
    - statuses:
        - planned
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
        - planned
      kinds:
        - bugfix
        - refactor
      when:
        - selected
      priority: 45
---

# Distil proposed capabilities

Use the `control-directory` workflow before accessing Specle records.

Derive a change's proposed changes to current capabilities into its own `capabilities.md`. This is a planning artifact; do not modify `.specle/capability/`. Successful distillation advances `planned` work to `distilled`. The `capability-merge` workflow stages implemented work and reconciles it after delivery reaches the default branch.

## Short operation locks

Use the `capability-snapshot` workflow when inspecting or applying shared capability records.

Lock the target change and `--capability` for the bounded capability snapshot and proposal or status update. Use the `operation-locks` workflow.

## Workflow

For capability mapping and proposal mutation, acquire `specle lock --capability <change-name>` before reading or writing the protected records. Release before discussing uncertainty with the user, then reacquire and reread before continuing. Unlock promptly after the bounded operation.

1. Select the named active change under `.specle/changes/`, or the current selected change when no name was given. Preserve the existing selection. If it is `defined`, `estimated` or `designed`, first complete its applicable estimate, design and tasks stages, or use the `sidecar-preparation` workflow for an abbreviated sidecar, using a preparation-only hand-off that returns after each stage without invoking another skill. If named unselected planning leaves the durable status unchanged, explicitly set that change to `planned` after all applicable artifacts exist; do not replace the selection. Stop if required preparation or a user decision fails. Read its `story.md`, `requirements.md`, `design.md` and `tasks.md` when present, and relevant current capability records. Never use an archived change as the target.
2. Identify capabilities that the intended implementation adds, updates or deletes, and compare the proposal with the current roster. Discuss conflicts or uncertainty with the user before proceeding. Record the intended final requirements and WHEN/THEN scenarios, not claims that unimplemented work is current behaviour.
3. If the change affects capabilities, create or refresh its `capabilities.md` with named `added`, `updated` and `deleted` capability sections as applicable, including the intended requirement and scenario changes and concise source references. Describe which existing requirements and scenarios are affected so completion can preserve the others. Leave a current proposal unchanged on repeated invocation. Preserve unrelated user-authored content and report ambiguity. If no capability is affected, omit the file; remove a prior generated proposal that is no longer applicable, preserving any user-authored content and reporting conflicts.
4. After successful distillation, set the active change status to `distilled` and update its numeric Unix-second `updated_at`, whether a proposal was created or omitted. Preserve other status fields and the selection. Return to the invoking workflow for build; a named unselected change remains unselected and awaits activation. Revision repeats distillation after source documents change.

## Boundaries

- Do not update or delete current capability records during distillation; use the `capability-merge` workflow at its applicable implementation and delivery boundaries.
- Do not record capability fields or extraction dates in `status.json`; `distilled` is the lifecycle status.
- Do not use this skill for one-off archive reconstruction.
