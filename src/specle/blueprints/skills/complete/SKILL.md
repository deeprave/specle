---
specle_managed: true
specle_version: "1.1.0"
name: complete
specle_group: Integration
requires:
  - commit
  - triage
  - resolve
description: >-
  Finalise or resume delivery for a committed Specle change.
usage: >-
  Use after committed delivery to finalise it, request final merge where applicable, or resume a missing finalisation phase.
lifecycle:
  accepts:
    - committed
    - complete
    - paused
    - spiking
  transitions:
    - from:
        status: spiking
        kind: spike
      to:
        status: paused
        kind: spike
      next: activate
    - from:
        status: spiking
        kind: spike
      to:
        status: complete
        kind: spike
    - from:
        status: paused
        kind: spike
      to:
        status: complete
        kind: spike
    - from: committed
      to: complete
    - from:
        status: committed
        kind: spike
      to:
        status: complete
        kind: spike
  terminal:
    - complete
---

# Complete delivery

Use the `control-directory` workflow before accessing Specle records.

`complete` is the normal finalisation workflow. It completes the delivery and records the terminal state in the shared control directory. `syncspecs` subsequently archives the complete spec directory, including any user-owned `references/` material, without interpreting or reconstructing it.

Before completion changes a spec or an associated sidecar, check its reservation under `.agents/policies/reservation.md`. Keep each reservation through the completion operation and release it after completion succeeds and the session no longer works on the spec. Preserve unrelated reservations.

## Completion and deferred archival

`complete` finalises the delivery and records the eligible change and sidecars as `complete` in the resolved control directory. Reconcile and apply their accepted capability proposals under the capability lock, following the existing conflict and user-interaction rules. Preserve the delivery model's remaining merge, push and authorisation requirements. Retain its session association for `session clean`; release its reservations under the reservation policy after completion succeeds and the session no longer works on the spec. Remove only matching worktree-local selectors and sidecar registrations at the applicable successful completion boundary.

Leave completed spec directories in the active collection for `syncspecs` to archive and synchronise. Do not create or push an additional spec archival commit on a worktree delivery branch, or require a recovery PR solely for archival. Paused spikes retain their records for `syncspecs`; they do not require a project commit.

## Short operation locks

Use the `capability-snapshot` workflow when inspecting or applying shared capability records.

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Acquire the complete set of affected spec and collection locks for bounded checks and mutations. Include `--capability` when comparing or applying proposals. Release locks before user interaction or external delivery, then reacquire and reread before mutation. Use the `operation-locks` workflow and follow the reservation policy.

## Workflow

Treat `release` as selected change-like work and `docs` as a named sidecar, preserving their applicable lifecycle, reservation and delivery safeguards. A docs sidecar does not require a detailed task plan; a release does not require a capability proposal or release-specific distillation. Preserve kind-specific requirements when reconciling findings and applying the workflow below.

1. Read the selected or explicitly named spec, its status and delivery evidence, the local selectors, and applicable lifecycle, delivery and context policies. A spiking or paused spike follows the spike-record procedure below. For a normal change or sidecar, require `committed` or an active `complete` record with unfinished delivery; preserve already recorded state on resumption.
2. Determine the delivery model and recorded delivery identity. Include only sidecars committed on the same delivery; leave other sidecars active. Before authoritative mutation, check every participating reservation. Confirm current review findings are resolved. Require the checkout to match the recorded branch for its current delivery phase; on a mismatch report the expected and actual branches and stop without stashing, switching or guessing. If the delivery identity or user authority is insufficient, report the exact issue and stop before the affected action.
3. Compare each participating spec's final capability proposal with the current capability records under the appropriate locks. Preserve unrelated content and existing edits. Release locks before asking about any conflict, then reacquire, reread and reassess. Apply agreed changes as a bounded operation with recoverable preimages; report failures without claiming success. A missing proposal requires no capability update.
4. Generate the completion summary and record `complete` and current `updated_at` for each newly completed spec, preserving existing terminal timestamps and delivery identity. Leave the complete records in the active collection; `syncspecs` handles relationship cleanup and archival. Remove completed sidecars from the local registry and retain the session association for `session clean` and release reservations after completion succeeds and the session no longer works on the spec. Preserve unrelated selectors, associations, reservations and work.
5. Complete the configured delivery: for local branch models, merge the recorded delivery branch into its configured target and push only when configured; for PR delivery, request auto-merge where permitted and synchronise after merge. Direct delivery follows the project's existing delivery evidence. Do not create or push a separate spec archival commit or recovery PR. If the final delivery event is pending or fails, retain the matching selector and report the precise condition; on explicit resumption inspect recorded evidence and perform only the missing phase. After the applicable final delivery event succeeds, under the affected spec locks write an ignored `.completed.json` in each participating complete spec directory containing the final delivery event time when available, or the time its success was observed. If delivery remains pending or fails, do not write it; leave the spec routed to `complete` for retry. Clear the matching selector only when the applicable final delivery event succeeds. A named non-selected target never replaces the local selection.

## Spike records

A spike records its findings and outcome and may produce a new spec or bugfix. It does not otherwise create a project commit or a progress-delivery branch. Preserve any experimental work according to the user’s direction. When the user confirms the investigation is finished, set the spike status to `complete` and write its ignored `.completed.json` with the completion time; there is no project delivery event to wait for. After both updates succeed, clear `current-change` only if it still names that spike; preserve any other selection. Spec record delivery and archival are handled by `syncspecs`.

## Boundaries

- Never act when the recorded delivery branch or target does not match the applicable delivery phase.
- Never discard staged or unstaged work. Local branch delivery follows the same user-directed handling of obstructing tracked work as PR delivery. If tracked changes prevent the exceptional recovery branch switch, stop and let the user decide how to preserve them; untracked files do not require preservation.
- For normal final delivery, request auto-merge where permitted; `syncspecs` handles archival separately.
- Do not add a delivery-tracking store, notification service, polling loop, inferred branch relationship, automatic branch deletion, mutable completion event, or completion commit SHA.
- A jointly delivered sidecar is completed with its parent; an independently delivered committed sidecar may be completed by name.

## Next

- `complete <spec-name>` — resume only the missing finalisation phase, including a local merge or upstream push, or synchronise after the relevant PR merges.
- `triage <spec-name>` — when external feedback arrives before archive finalisation.
