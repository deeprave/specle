# Requirements: complete a change without keeping it current

## First completion

1. For shared remote branch-and-PR delivery, after implementation and review are finished, the first `complete` SHALL return the primary worktree to the configured main branch or detach a linked worktree at the current upstream main commit, and clear only the matching current-change selector even when the PR is awaiting merge. Preserve delivery identity and sufficient state for finalisation and follow-up.
2. Local-only delivery, including local branch models, and shared direct delivery SHALL continue to require only one completion.

## Follow-up delivery

1. An active `complete` change without `.completed.json` SHALL remain activatable and triageable regardless of the original PR state. Activation SHALL reject a finally closed change when `.completed.json` exists.
2. Follow-up on that completed change SHALL use a fresh branch-and-PR delivery, preserving original delivery evidence and actual PR state. The new delivery SHALL not silently reuse or overwrite the prior PR. If the original PR is closed without merging, completion and sync SHALL report that fact accurately.
3. A separately delivered completed bugfix, refactor or docs sidecar SHALL support the same follow-up safeguards without replacing an active primary selection. Jointly delivered sidecars remain associated with their parent delivery.
4. For a paused change, established pause recovery SHALL finish before completed-change follow-up proceeds, preserving saved work and reporting recovery failures.
5. When the original PR is still open, select the follow-up PR base and target case by case. A merge into an intermediate branch SHALL NOT by itself establish final delivery to the configured main branch. Preserve prior delivery evidence in the change record.

## Completion without selection

1. `complete <change-name>` SHALL support an eligible named change without requiring it to be current, whether or not another change or sidecar is active. It SHALL preserve unrelated selections and sidecar registrations.
2. After the recorded PR merges, named completion SHALL refresh the remote main and update the current checkout: update local main when on main, or rebase the current branch onto the refreshed remote main when on a branch. Preserve work and report conflicts or blocked operations for resolution.

## Synchronisation

1. `sync` SHALL discover complete changes awaiting PR finalisation and perform the applicable completion work when their recorded delivery is eligible.
2. When merges have occurred, `sync` SHALL fetch and fast-forward local main. Preserve active work and handle conflicts, inaccessible branches and worktree constraints without data loss.
3. Preserve the configured delivery policy and any required authorisation for external writes. Do not infer that an open PR has merged or fabricate delivery evidence.
4. When a completion record needs delivery, `sync` SHALL deliver it. Once delivery is confirmed, if there is no completion record to deliver, `sync` SHALL skip that record-delivery step.

## Session hand-off and reuse

1. `session clean` SHALL ensure the applicable completion hand-off, release the matching selection and session association, and leave the worktree available for reuse. It SHALL NOT wait for an open PR to merge merely to release the worktree, or delete the worktree or its delivery branch.
2. `session close` SHALL perform any necessary hand-off and then remove a safely disposable linked worktree, preserving work, respecting host activity and never removing the primary worktree.
3. `session new` SHALL support preparing and reusing a suitable worktree, then creating or selecting the next change branch and recording its change, branch and worktree association in the shared registry. Preserve existing new-worktree support and reservation checks.
4. Before detaching or removing an association, session cleanup SHALL inspect the affected worktree and preserve its checkout and association when another change or sidecar is active.
5. Completion and session cleanup SHALL coordinate without recursive invocation. If a hand-off, switch, registry update or safe removal cannot finish, report the actual state and preserve recoverable work and associations.

## Overlap

`add-completeless-support` was split into smaller changes, several already delivered. This change closes a remaining early-release and finalisation gap while retaining `complete`. Review the remaining overlap during activation and preserve independence; do not reimplement delivered work or impose a dependency on the broader proposal.
