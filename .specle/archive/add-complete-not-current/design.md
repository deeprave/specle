# Design: complete a change without keeping it current

## Overview

Extend the existing completion, activation, triage and sync workflows for branch-and-PR delivery. The initial completion releases the local selection while retaining the existing `complete` record and its delivery identity. Final delivery remains evidenced by `.completed.json`; reuse the existing deferred archival through `sync`. Other delivery models retain their existing single-completion behaviour.

## Workflow

1. On initial selected completion of an open branch-and-PR delivery, retain the established completion and capability processing and request auto-merge according to policy. Return the primary worktree to the configured main branch, or detach a linked worktree at the current upstream main commit without trying to check out a branch owned elsewhere. Preserve work and delivery evidence, clear only the matching selection and release its session association. An unmerged PR has no `.completed.json`; the change stays `complete` and can be finalised later. After clearing the selection, invoke session cleanup for the released change so that the worktree can be associated with the next change; preserve its reservation according to policy.
2. An active `complete` change without `.completed.json` can be activated and triaged regardless of the original PR state. If paused, first perform the established pause recovery. Follow-up starts a fresh branch-and-PR delivery, retaining original delivery evidence and reporting the original PR state accurately. A change with `.completed.json` is finally closed and cannot be activated. Separately delivered completed sidecars follow the same rule without displacing a selected primary; jointly delivered sidecars remain associated with their parent delivery. When the original PR is still open, select the follow-up base and target case by case from the actual dependency and project delivery policy; obtain user direction when the intended target is unclear. A follow-up that targets an intermediate PR branch is not finally delivered to main merely because that follow-up PR merges.
3. Named `complete <change>` can finalise an eligible non-selected record without replacing current selectors or sidecar registrations. If that named change is already released and its PR is unmerged, report it pending without switching or detaching the invoking checkout or cleaning another session. After confirming its recorded PR merged, fetch the configured remote main. If the current checkout is main, update it according to the configured delivery policy; on another branch, rebase that current branch onto refreshed remote main. Preserve all current work and report conflicts or blocked operations with their actual recoverable state. Record `.completed.json` only after final delivery and required local synchronisation succeed.
4. Extend `sync` to discover completed records awaiting final delivery, inspect their recorded PR through the configured integration and invoke the applicable named completion for merged work. Keep open or indeterminate deliveries pending. When finalising merges, fetch and fast-forward local main when possible without overwriting active work or violating worktree ownership. Deliver pending inventory through the existing configured model; if nothing needs delivery, do not create a record-delivery commit or PR. Preserve the existing scoped inventory and reservation safeguards, and revise sync's preflight only as needed for the agreed finalisation behaviour.

## Session hand-off and reuse

Make `session clean` prepare an associated worktree for reuse: ensure its change has reached the appropriate completion hand-off, preserve an unmerged PR and delivery branch, remove the matching local selection and release only the inspected session association. A linked worktree becomes detached at the current upstream main commit rather than checking out `main`; the primary worktree returns to its configured main branch. A shared hand-off procedure or explicit caller context prevents recursion between `complete` and `session clean`.

Add `session close` to perform the hand-off if needed and then remove a linked worktree only when Git and the host permit safe disposal. Accept a change or worktree path, or the current worktree when no target is supplied, so a worktree remains closable after its association has already been cleaned. Defer association removal until worktree removal succeeds when close invokes cleanup. Never remove the primary worktree or discard staged, unstaged, untracked or ignored work. If the host is using the worktree and cannot release it, report the remaining step instead of claiming removal.

Extend `session new` to prepare a suitable worktree for reuse, create or select the new change branch at the configured current base, and register its new association. Use the existing revision-checked registry removal and registration interfaces; preserve the old association until its hand-off succeeds, and report the actual branch and association if a later step fails. Retain support for creating a separate worktree and session, and preserve reservation ownership boundaries.

## Change directories across branch switches

A shared control directory inside the switching checkout may contain a change record that exists only on the PR branch. Completion and later reactivation use the managed `change-checkout` workflow to preserve the entire affected directory, including ignored and user-owned content, across the switch or checkout update. The workflow verifies a temporary snapshot, preserves the Git index, checks destination collisions, and retains the snapshot and reports recovery details on failure. Do not copy a separate control directory that is unaffected by the switch. The user confirmed this approach after a local Git fixture reproduced the blocked checkout.

## State and failure handling

Retain the current delivery fields in `status.json` and `.completed.json`. Record the latest delivery in the existing `delivery` object and preserve prior delivery objects in a `delivery.previous` array within the same change record, without a separate ledger. When triage decides that this change needs follow-up, record `delivery.follow_up.state: pending` until the new PR identity is recorded, so an interrupted workflow cannot finalise the previous delivery by mistake. A stacked follow-up remains pending until its required delivery chain reaches the configured final target; do not write `.completed.json` based solely on a merge into an intermediate branch. The absence of `.completed.json` means finalisation remains pending, not proof that a PR is open. `.completed.json` determines whether activation is finally closed; PR identity and actual integration state remain relevant delivery evidence and must not be guessed. Preserve the earlier delivery when recording the new PR. Keep selectors, sidecars and unrelated reservations untouched when operating on a named non-selected change. Coordinate bounded record updates using the existing operation-lock and reservation workflows; do not hold locks across user interaction, Git or network operations. On conflicts, failed switches, blocked worktree updates or unavailable integrations, preserve the actual recoverable state and report the next action; never discard work or fabricate delivery evidence. Apply configured authorisation boundaries to external writes.

## Capabilities

- **Updated: delivery** — release an open-PR change locally, reactivate unmerged work and finalise a named change without taking selection.
- **Updated: inventory** — discover eligible pending completions during synchronisation, update local main and avoid empty record delivery.
- **Updated: review** — permit triage of a completed change until final closure, with a separate follow-up delivery.
- **Updated: workflow** — clean, close and reuse session worktrees with accurate associations.

## Verification

Exercise supported behaviours using isolated Git repositories and representative integration fixtures: open and merged PRs; release and reactivation; triage of unmerged and merged delivery; named completion with another selected change and sidecars; main and feature-branch updates; conflicts and worktree ownership; sync discovery and no-op delivery; and the other delivery models. Check installed and blueprint guidance, lifecycle routing and documentation, including the `specle` skill Mermaid overview and its installed copy. Use positive behaviour and specified error-contract checks, not tests that assert removed interfaces are absent. Run the project quality gates and applicable documentation and Specle validation checks.

## Related work

Existing `.completed.json` and sync archival already implement final-delivery evidence and deferred record delivery. Reuse them. Examine `add-completeless-support` during implementation, but do not depend on it or decide its disposition as part of this change.

Completed-origin triage explicitly moves the change to `triaged` when same-change follow-up is required; scopes with no same-change work retain or restore `complete` after any outstanding review actions. Activation checks final closure and pause recovery before kind-specific preparation, including docs and release work.

Completed-origin triage records its originating status and the current finding IDs before the lifecycle transition. Resolve rereads that scope on hand-off or retry so that no-action and separately routed outcomes restore the correct state.

When findings from a completed change create a separate change, resolve restores the original change to `complete` once the separate route is reconciled, preserving its delivery evidence.
