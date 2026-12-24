---
specle_managed: true
specle_version: "1.0.0"
name: revise
specle_group: Planning
description: >-
  Revise changes and plans after accepted feedback.
usage: >-
  Use when accepted feedback changes requirements, design, or tasks; do not use it for an implementation-only defect.
lifecycle:
  accepts:
    - defined
    - estimated
    - designed
    - planned
    - distilled
    - spiking
    - building
    - verified
    - approved
    - triaged
    - committed
  transitions:
    - from:
        status: building
        kind: release
      to:
        status: planned
        kind: release
      next: build
    - from:
        status: building
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: verified
        kind: release
      to:
        status: planned
        kind: release
      next: build
    - from:
        status: verified
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: approved
        kind: release
      to:
        status: planned
        kind: release
      next: build
    - from:
        status: approved
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from: building
      to: planned
      next: distil
    - from: verified
      to: planned
      next: distil
    - from: approved
      to: planned
      next: distil
    - from:
        status: defined
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: triaged
        kind: release
      to:
        status: planned
        kind: release
      next: build
    - from:
        status: triaged
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: committed
        kind: release
      to:
        status: planned
        kind: release
      next: build
    - from:
        status: committed
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from: defined
      to: defined
      next: estimate
    - from: estimated
      to: defined
      next: estimate
    - from: designed
      to: defined
      next: estimate
    - from: planned
      to: defined
      next: estimate
    - from: distilled
      to: defined
      next: estimate
    - from: triaged
      to: planned
      next: distil
    - from: committed
      to: planned
      next: distil
---

# Revise a change

Apply the lifecycle policy when recording a transition.

Preserve one change's history when accepted feedback exposes an error in its requirements,
architecture, or assumptions. Revise the existing planning artifacts in place so that the next
implementation work remains part of the same change.

Use this skill after feedback has been triaged and accepted (or varied) by the user. It is not the
path for an implementation-only defect whose requirements, design, and task plan remain valid;
define a bugfix and activate it when execution is requested.

## Short operation locks

Lock the target change for bounded planning artifact and status updates; lock any additional affected change records together. Use the `operation-locks` workflow.

## Change independence

Apply the change-independence rules in the lifecycle policy. Make any permitted dependency visible in the affected change artifacts and context.

## Workflow

Treat `release` as selected change-like work and `docs` as a named sidecar, preserving their applicable lifecycle, reservation and delivery safeguards. A docs sidecar does not require a detailed task plan; a release does not require a capability proposal or release-specific distillation. Preserve kind-specific requirements when reconciling findings and applying the workflow below.

For a revised release or docs change, reconcile the applicable artifacts without creating a detailed docs task plan and preserve any prior delivery evidence. Continue active work to its kind-specific Build route; an unregistered docs sidecar awaits named activation. Do not require normal-change estimation or distillation on corrective re-entry.

For accepted feedback on an active spike, revise its applicable investigation artifacts, retain `spiking`, and resume the investigation at the interrupted decision point. Do not send the spike through normal implementation, distillation or delivery.

Use the `target` workflow with the eligibility and selection rules below.

1. Identify the target from `.specle/current-change` and per-change `status.json`. Default to the selected normal change. A `bugfix`, `refactor`, or `docs` sidecar, a spike, or a committed normal change is valid only when the user explicitly names it; preserve the local selection throughout that non-selected revision. Reject archived targets: they are immutable, and a later defect requires independent work. Do not create a new change, switch to an unrelated one, or split accepted review feedback into a separate change.
2. Read the feedback and its accepted disposition. For a normal target, read `requirements.md`, `story.md`, `design.md`, and `tasks.md` when present. For an abbreviated target, read its `story.md` and `tasks.md`.
   Read the applicable lifecycle and authoritative `.agents/project/` documents before revising architecture or contracts.
3. Classify each accepted finding:
   - **Requirements impact** — the user-facing behaviour, contract, acceptance criteria, or
     constraints are wrong or incomplete. Revise the requirements/change.
   - **Design impact** — the requirement remains valid but the architecture, API choice,
     assumption, error policy, or data flow is wrong. Revise `design.md`.
   - **Task impact** — the implementation plan no longer reaches the corrected requirements and
     design. Revise `tasks.md`.
   - **Abbreviated-contract impact** — for a bugfix, the defect description, expected behaviour, root cause, or fix approach is wrong or incomplete; for a refactor, the target state, behavioural invariants, baseline evidence, or approach is wrong or incomplete. Revise the abbreviated `story.md`.
     A finding may affect more than one artifact. Ask only when its intended contract cannot be
     determined from the accepted disposition and repository evidence.
4. Revise every affected artifact in place:
   - When `acceptance.md` exists, reconcile its scenarios with changed requirements and uncheck scenarios whose previously recorded evidence is no longer valid. Do not create it retroactively for an existing change that lacks it.
   - Update the requirements/change only when the contract needs correction; do not rewrite it for
     an implementation-only repair.
   - Update the design whenever an accepted finding invalidates its architecture or assumptions.
     Keep interfaces, data flow, failure policy, and test strategy aligned with the corrected
     contract.
   - Reconcile tasks after requirements/design changes. Preserve completed work as history, reopen
     tasks whose claimed outcome is invalidated, and add precise unchecked tasks for new work.
     Remove only tasks made genuinely obsolete, noting why when that would otherwise be unclear.
   - For an abbreviated target, revise only its `story.md` and `tasks.md`. Preserve valid completed tasks, reopen invalidated tasks, and add precise unchecked tasks for accepted changes.
5. Regenerate a normal target's `story.md` if the requirements changed. Update only its `status.json` with a concise revision note and current Unix-second `updated_at`. For a selected normal target in any pre-build state (`defined`, `estimated`, `designed`, `planned`, or `distilled`), invalidate prior verification and review and reset the lifecycle status to `defined`. Preserve existing planning artifacts for reconciliation, then revisit the pre-build chain from estimate. For a normal target in `building`, `verified`, or `approved`, invalidate affected verification and review evidence and set its status to `planned`. For a named committed normal target, update only its matching status to `planned`, retain its delivery reference, and preserve the local selection. For an abbreviated target, update only its `story.md`, `tasks.md`, and status to `planned`; do not alter `.specle/current-change`.
6. For a pre-build normal revision, preserve selection and invoke `estimate <change-name>` directly; do not re-run activation or explanation. For an abbreviated target, revise its artifacts, set it to `planned`, then invoke `distil <change-name>`. For a building, verified, approved, triaged or committed normal target, invoke `distil <change-name>` after the revised artifacts reach `planned`. Preserve the existing selection.
7. Report the accepted feedback, which artifacts changed, any reopened or added tasks, and the
   resulting next step.
8. After a successful revision, read `.agents/project/automation.md`. In `decision-gated` mode, invoke the recorded next local skill with the selected target name; otherwise report it and wait.

## Important

- Accepted review feedback authorises revision of the target change's planning artifacts; do not
  ask for a second confirmation merely to update them.
- Never create a new change, a separate review-fix change, or replacement design solely to address
  accepted feedback for the target change.
- Retain the original change directory and its Git history. Keep revision notes concise; link the
  accepted finding or review source when that materially explains the correction.
- Do not implement code, reply to reviewers, resolve threads, commit, or change external state
  during revision unless the user separately asks.

## Next

- `activate` — resume a revised pre-build normal change.
- `build` — implement the reconciled active normal plan.
- `build <change-name>` — resume reconciled abbreviated work.
