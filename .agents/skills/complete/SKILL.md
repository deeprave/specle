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
  transitions:
    - from:
        status: paused
        kind: spike
      to:
        status: paused
        kind: spike
      next: activate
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

Resolve shared record paths through `.agents/policies/control-paths.md` before using the paths in this skill.

`complete` is the normal finalisation workflow. It completes the delivery and records the terminal state in the shared control directory. `syncspecs` subsequently archives the complete spec directory, including any user-owned `references/` material, without interpreting or reconstructing it.

Before completion changes a spec or an associated sidecar, check its reservation under `.agents/policies/reservation.md`. Keep each reservation through the completion operation and release it after completion succeeds and the session no longer works on the spec. Preserve unrelated reservations.

## Completion and deferred archival

`complete` finalises the delivery and records the eligible change and sidecars as `complete` in the resolved control directory. Reconcile and apply their accepted capability proposals under the capability lock, following the existing conflict and user-interaction rules. Preserve the delivery model's remaining merge, push and authorisation requirements. Retain its session association for `session clean`; release its reservations under the reservation policy after completion succeeds and the session no longer works on the spec. Remove only matching worktree-local selectors and sidecar registrations at the applicable successful completion boundary.

Leave completed spec directories in the active collection for `syncspecs` to archive and synchronise. Do not create or push an additional spec archival commit on a worktree delivery branch, or require a recovery PR solely for archival. Paused spike progress delivery remains its separate workflow.

## Short operation locks

Acquire the complete set of affected spec and collection locks for bounded checks and mutations. Include `--capability` when comparing or applying proposals. Release locks before user interaction or external delivery, then reacquire and reread before mutation. Follow `.agents/policies/locking.md` and the reservation policy.

## Workflow

1. Read the selected or explicitly named spec, its status and delivery evidence, the local selectors, and applicable lifecycle, delivery and context policies. A paused spike follows the separate progress-delivery procedure below. For a normal change or sidecar, require `committed` or an active `complete` record with unfinished delivery; preserve already recorded state on resumption.
2. Determine the delivery model and recorded delivery identity. Include only sidecars committed on the same delivery; leave other sidecars active. Before authoritative mutation, check every participating reservation. Confirm current review findings are resolved. Require the checkout to match the recorded branch for its current delivery phase; on a mismatch report the expected and actual branches and stop without stashing, switching or guessing. If the delivery identity or user authority is insufficient, report the exact issue and stop before the affected action.
3. Compare each participating spec's final capability proposal with the current capability records under the appropriate locks. Preserve unrelated content and existing edits. Release locks before asking about any conflict, then reacquire, reread and reassess. Apply agreed changes as a bounded operation with recoverable preimages; report failures without claiming success. A missing proposal requires no capability update.
4. Generate the completion summary and record `complete` and current `updated_at` for each newly completed spec, preserving existing terminal timestamps and delivery identity. Leave the complete records in the active collection; `syncspecs` handles relationship cleanup and archival. Remove completed sidecars from the local registry and retain the session association for `session clean` and release reservations after completion succeeds and the session no longer works on the spec. Preserve unrelated selectors, associations, reservations and work.
5. Complete the configured delivery: for local branch models, merge the recorded delivery branch into its configured target and push only when configured; for PR delivery, request auto-merge where permitted and synchronise after merge. Direct delivery follows the project's existing delivery evidence. Do not create or push a separate spec archival commit or recovery PR. If the final delivery event is pending or fails, retain the matching selector and report the precise condition; on explicit resumption inspect recorded evidence and perform only the missing phase. Clear the matching selector only when the applicable final delivery event succeeds. A named non-selected target never replaces the local selection.

## Paused spike progress delivery

For a paused spike, deliver its in-progress Specle records, not the experimental WIP. When retained WIP exists, verify its commit and any required push completed first and that the spike record identifies its branch, commit and remote where applicable. If no WIP is retained, do not require WIP evidence. Preserve the spike as `paused`, its activity history, partial findings and any related new spec records explicitly selected for this delivery. Do not archive the spike, set `complete` or `committed`, create a finalisation archive, or include experimental commits in the record-delivery branch.

Create a distinct `spike/<spec-name>-<uuid>` progress-delivery branch from the exact `spike_base_commit` captured when the spike started or its WIP was rebased, not the WIP tip or a later target commit. This excludes all experimental commits even when the target advances; use a consistent compact UUID suffix and include only the selected spec record changes. On retry reuse the recorded branch instead of minting another. Inspect the index and worktrees before staging; preserve unrelated staged, unstaged and untracked work, and stop if the records cannot be separated safely. Do not automatically stash, discard, or overwrite work. Record enough progress delivery identity in the spike record to resume safely, including the branch and target and, once known, the PR reference; use existing status record extension fields, not a separate tracking store. Commit only the selected records. A follow-up commit may record a newly created PR reference; do not rewrite pushed commits.

Use the configured delivery model: for local branch delivery, merge the progress branch into the local target in the worktree that owns that branch; inspect `git worktree list --porcelain` and the owning worktree first. If it cannot be used safely, report the obstruction without switching or disturbing either worktree; for the upstream variant, also push the target; for direct upstream delivery, push the record commit; for branch-and-PR delivery, push the isolated record branch, create or update its PR and request auto-merge. For local-only Git, commit the records locally. Follow the project’s authority and branch policy, and do not silently merge a PR. If PR merge is pending, report it and leave the spike paused. On explicit retry, inspect the recorded branch, commit history and PR evidence to perform only the missing commit, push, PR, auto-merge, merge confirmation or synchronisation step; do not duplicate activity periods or commits. Report ambiguity instead of guessing. Before `activate` resumes WIP, ensure the progress record has reached the configured delivery target. Once a replacement WIP branch is safely committed, published if shared, and its identity is durably delivered, remove the superseded WIP refs; otherwise retain the old refs for hand-off and recovery.

## Empty spike branch cleanup

On final completion of a spike, inspect its recorded local spike branch against its configured base. If it has no commits of its own and is not checked out, remove that local branch. Do not do this for a pause, an unmerged branch with unique commits, or a branch in use by a worktree; report any cleanup that cannot safely finish. Preserve retained WIP branches and do not delete remote refs except the superseded WIP refs handled above.

## Boundaries

- Never act when the recorded delivery branch or target does not match the applicable delivery phase.
- Never discard staged or unstaged work. Local branch delivery follows the same user-directed handling of obstructing tracked work as PR delivery. If tracked changes prevent the exceptional recovery branch switch, stop and let the user decide how to preserve them; untracked files do not require preservation.
- For normal final delivery, request auto-merge where permitted; `syncspecs` handles archival separately.
- Do not add a delivery-tracking store, notification service, polling loop, inferred branch relationship, automatic branch deletion outside the spike cleanup described above, mutable completion event, or completion commit SHA.
- A jointly delivered sidecar is completed with its parent; an independently delivered committed sidecar may be completed by name.

## Next

- `complete <spec-name>` — resume only the missing finalisation phase, including a local merge or upstream push, or synchronise after the relevant PR merges.
- `triage <spec-name>` — when external feedback arrives before archive finalisation.
