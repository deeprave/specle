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

`complete` is the normal finalisation workflow. It completes the delivery and records the terminal state in the shared control directory. `sync` subsequently archives the complete change directory, including any user-owned `references/` material, without interpreting or reconstructing it.

Before completion changes a change or an associated sidecar, check its reservation under `.agents/policies/reservation.md`. Keep each reservation through the completion operation and release it after completion succeeds and the session no longer works on the change. Preserve unrelated reservations.

## Completion and deferred archival

`complete` finalises the delivery and records the eligible change and sidecars as `complete` in the resolved control directory. Use the `capability-merge` workflow to stage implemented capability changes and reconcile them only after the relevant work reaches the configured default branch. Preserve the delivery model's remaining merge, push and authorisation requirements. Release reservations under the reservation policy after completion succeeds and the session no longer works on the change. Remove only matching worktree-local selectors and sidecar registrations at the applicable successful completion boundary, then invoke `session clean <change-name>` for the completed change's session association.

Leave completed change directories in the active collection for `sync` to archive and synchronise. Do not create or push an additional change archival commit on a worktree delivery branch, or require a recovery PR solely for archival. Paused spikes retain their records for `sync`; they do not require a project commit.

## Short operation locks

Use the `capability-snapshot` workflow when inspecting or applying shared capability records.

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Acquire the complete set of affected change and collection locks for bounded checks and mutations. Include `--capability` when comparing or applying proposals. Release locks before user interaction or external delivery, then reacquire and reread before mutation. Use the `operation-locks` workflow and follow the reservation policy.

## Workflow

Treat `release` as selected change-like work and `docs` as a named sidecar, preserving their applicable lifecycle, reservation and delivery safeguards. A docs sidecar does not require a detailed task plan; a release does not require a capability proposal or release-specific distillation. Preserve kind-specific requirements when reconciling findings and applying the workflow below.

Before normal completion preflight, an explicitly named active change with follow-up in progress may request reconciliation of earlier delivered capability effects. Check its reservation, current and previous delivery evidence, and pending capability sections. If an earlier delivery reached the configured default branch, use the `capability-merge` workflow in reconcile mode for only its evidenced effects. Preserve the follow-up status, delivery intent, branch, selection, session and undelivered effects; do not write `.completed.json` or archive the change. Report unavailable or ambiguous evidence without guessing. Return after this capability-only path; it does not complete the follow-up.

1. Read the selected or explicitly named change, its status and delivery evidence, the local selectors, and applicable lifecycle, delivery and context policies. A spiking or paused spike follows the spike-record procedure below. For a primary change or sidecar, require `committed` or an active `complete` record with unfinished delivery; preserve already recorded state on resumption.
2. Determine the delivery model and recorded delivery identity. Include only sidecars committed on the same delivery; leave other sidecars active. Before authoritative mutation, check every participating reservation. Confirm current review findings are resolved. For the initial selected delivery, require the checkout to match its recorded branch; on a mismatch report the expected and actual branches and stop without stashing, switching or guessing. For an explicitly named non-selected branch-and-PR change, retain the current checkout and selectors while inspecting its recorded delivery; do not require its branch to be checked out. If the delivery identity or user authority is insufficient, report the exact issue and stop before the affected action.
   If `delivery.follow_up.state` is `pending`, use the earlier-delivery capability-only path above when explicitly named; otherwise preserve the record and report that follow-up must be delivered before finalisation. For any recorded PR that is closed without merge, report that outcome and retain the change for follow-up; do not describe it as pending merge or record final completion. If an explicitly named non-selected change is already `complete` and its PR is open, perform any outstanding authorised auto-merge request and recheck the PR. If it remains open, report the pending delivery and return without changing the invoking checkout, selectors, session association, change record or capabilities. If the recorded PR is closed without merging, report that outcome and retain the record for follow-up; do not describe it as pending merge. If it has merged, continue with finalisation subject to the final-target check below.
3. Use the `capability-merge` workflow in stage mode for each participating change whose implemented work affects capabilities. Preserve confirmed content, unrelated pending sections and existing edits. If no proposal exists, inspect for existing pending sections owned by the change; preserve and report any section that cannot be reconciled from available evidence. Do not reconcile pending sections until the relevant work reaches the configured default branch.
4. Generate the completion summary and record `complete` and current `updated_at` for each newly completed change, preserving existing terminal timestamps and delivery identity. Leave the complete records in the active collection; `sync` handles relationship cleanup and archival. Remove completed sidecars from the local registry. Release reservations after completion succeeds and the session no longer works on the change. Preserve unrelated selectors, associations, reservations and work.
5. Complete the configured delivery: for local branch models, merge the recorded delivery branch into its configured target and push only when configured; for PR delivery, request auto-merge where permitted and synchronise after merge. Direct delivery follows the project's existing delivery evidence. Do not create or push a separate change archival commit or recovery PR. For a selected change with an open branch-and-PR delivery, once the initial hand-off succeeds, return a primary worktree to its configured main branch or detach a linked worktree at the current upstream main commit, preserving work; clear only the matching selector and retain `complete` and the delivery identity for later finalisation. For a non-selected unmerged change, report pending delivery without switching or detaching the invoking checkout or cleaning another session. Do not write `.completed.json` while the PR is unmerged. If the checkout update or another required hand-off fails, preserve the current selection and report the recoverable state. For other delivery models, retain the matching selector until their final delivery event succeeds. On explicit resumption inspect recorded evidence and perform only the missing phase.

   Before a selected change's open-PR checkout update, use the `change-checkout` workflow to preserve affected change directories and capability files. After the hand-off clears the matching selection, invoke `session clean <change-name>` for its association so that another change can register this worktree. When `complete` was invoked by `session clean` to perform that hand-off, return to the calling cleanup instead of invoking `session clean` again. Apply the session skill's safety checks; if cleanup fails, report the remaining association and preserve the pending delivery.

   A follow-up PR merged into an intermediate PR branch is not final delivery. Inspect the recorded target and actual delivery chain; write `.completed.json` only when the work has reached the configured final target and local synchronisation succeeds. A closed, unmerged prior PR is historical evidence, not proof that the current delivery failed or succeeded; report its state without requiring it to merge if the follow-up independently delivers the required work. If the chain or its outcome is unclear, retain the record and report the missing evidence.

   For non-PR delivery, after the configured delivery succeeds and the work reaches the default branch, use the `capability-merge` workflow in reconcile mode for each participating change before releasing its selection and claiming final completion. If reconciliation fails, preserve pending sections and report the remaining completion step.

   For a PR whose delivery has reached the final target, fetch the configured remote main. For the selected change's initial delivery, return the primary worktree to updated main or detach a linked worktree at refreshed remote main; update local main when possible without disturbing another worktree. For an explicitly named non-selected change, update the current checkout: update main when on main; otherwise rebase the current branch onto the refreshed remote main. Use the `change-checkout` workflow if affected change records or capability files would obstruct that update. Preserve current work and unrelated selectors and sidecars. If a switch, update or rebase is blocked or conflicts, report the actual state and retain work for resolution; do not discard or force-switch it. After the final delivery and required local synchronisation succeed, use the `capability-merge` workflow in reconcile mode for each participating change before recording final completion. For a local-only, local-branch or direct-delivery model, likewise reconcile only after its configured delivery reaches the default branch. If reconciliation fails, preserve the pending sections and report the remaining completion step. Then under the affected change locks reread the status, reservation and relevant session selections. If follow-up was started or the change is being worked on by another session, leave finalisation pending and report it. Otherwise write an ignored `.completed.json` in each participating complete change directory containing the final delivery event time when available, or the time its success was observed. Clear only a matching selector. A named non-selected target never replaces the local selection.

6. After successful final delivery, completion recording and matching local selector cleanup, release operation locks and invoke `session clean <change-name>` when the completed change has a session association, unless `session clean` invoked this completion for its own hand-off. In that case return to the caller to finish cleanup. Apply the session skill's safety checks; if cleanup cannot proceed, preserve the association and report the reason without undoing or misreporting the completed delivery. If no association exists, no cleanup is needed. This also applies when resuming an already completed change whose association remains.

## Spike records

A spike records its findings and outcome and may produce a new change or bugfix. It does not otherwise create a project commit or a progress-delivery branch. Preserve any experimental work according to the user’s direction. When the user confirms the investigation is finished, set the spike status to `complete` and write its ignored `.completed.json` with the completion time; there is no project delivery event to wait for. After both updates succeed, clear `current-change` only if it still names that spike; preserve any other selection. Then invoke `session clean <change-name>` for any associated session, with the same safety and failure handling as above. Change record delivery and archival are handled by `sync`.

## Boundaries

- Never act when the recorded delivery branch or target does not match the applicable delivery phase.
- Never discard staged or unstaged work. Local branch delivery follows the same user-directed handling of obstructing tracked work as PR delivery. If tracked changes prevent the exceptional recovery branch switch, stop and let the user decide how to preserve them; untracked files do not require preservation.
- For normal final delivery, request auto-merge where permitted; `sync` handles archival separately.
- Do not add a delivery-tracking store, notification service, polling loop, inferred branch relationship, automatic branch deletion, mutable completion event, or completion commit SHA.
- A jointly delivered sidecar is completed with its parent; an independently delivered committed sidecar may be completed by name.

## Next

- `complete <change-name>` — resume only the missing finalisation phase, including a local merge or upstream push, or synchronise after the relevant PR merges.
- `triage <change-name>` — when external feedback arrives before archive finalisation.
