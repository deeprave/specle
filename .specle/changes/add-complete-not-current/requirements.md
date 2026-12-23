# Requirements: complete a change without keeping it current

## First completion

1. For shared remote branch-and-PR delivery, after implementation and review are finished, the first `complete` SHALL release the local worktree to the configured main branch and clear only the matching current-change selector even when the PR is awaiting merge. Preserve delivery identity and sufficient state for finalisation and follow-up.
2. Local-only delivery, including local branch models, and shared direct delivery SHALL continue to require only one completion.

## Follow-up before merge

1. An open PR requiring conflict resolution or further review work SHALL be resumable through `activate <change-name>` at its existing lifecycle state and delivery branch.
2. The workflow SHALL support resolving conflicts or triaging and addressing new findings, then updating the existing PR branch with a normal push or force-with-lease as appropriate.

## Completion without selection

1. `complete <change-name>` SHALL support an eligible named change without requiring it to be current, whether or not another change or sidecar is active. It SHALL preserve unrelated selections and sidecar registrations.
2. After the recorded PR merges, named completion SHALL refresh the remote main and update the current checkout: update local main when on main, or rebase the current branch onto the refreshed remote main when on a branch. Preserve work and report conflicts or blocked operations for resolution.

## Synchronisation

1. `sync` SHALL discover complete changes awaiting PR finalisation and perform the applicable completion work when their recorded delivery is eligible.
2. When merges have occurred, `sync` SHALL fetch and fast-forward local main. Preserve active work and handle conflicts, inaccessible branches and worktree constraints without data loss.
3. Preserve the configured delivery policy and any required authorisation for external writes. Do not infer that an open PR has merged or fabricate delivery evidence.
4. When a completion record needs delivery, `sync` SHALL deliver it. Once delivery is confirmed, if there is no completion record to deliver, `sync` SHALL skip that record-delivery step.

## Overlap

`add-completeless-support` was split into smaller changes, several already delivered. This change closes a remaining early-release and finalisation gap while retaining `complete`. Review the remaining overlap during activation and preserve independence; do not reimplement delivered work or impose a dependency on the broader proposal.
