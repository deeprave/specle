# Proposed capability changes: completion without current selection

## Updated: delivery

Revise the open-PR completion scenario so initial completion can release the local selection while final delivery remains pending. Retain `.completed.json` for confirmed final delivery, support reopening without changing `complete` and creating a fresh follow-up delivery, and allow named finalisation without displacing other active work. Preserve the existing single-completion scenarios for other delivery models.

- **WHEN** a branch-and-PR change is initially completed while its PR remains open
- **THEN** the local selection can be released while delivery evidence remains available for later completion or follow-up.
- **WHEN** follow-up on an active completed change requires a new delivery
- **THEN** the follow-up uses a separate PR with a case-specific target and retains prior delivery evidence; merging into an intermediate branch alone does not establish final delivery to main.
- **WHEN** a named completed change's PR has merged
- **THEN** completion finalises it without selecting it and safely synchronises the current checkout.

## Updated: inventory

Extend the existing inventory synchronization and archival scenarios to discover eligible pending PR finalisations, update local main when applicable, and skip delivery when no record changes remain. Preserve the current scoped-inventory and worktree safeguards.

- **WHEN** sync finds completed changes awaiting PR finalisation
- **THEN** it finalises eligible merged deliveries and records their archival readiness before normal inventory delivery.

## Updated: review

Extend the existing triage scenario to an active completed branch-and-PR change that has not been finally closed, regardless of the original PR state.

- **WHEN** triage is invoked on a completed change without `.completed.json`
- **THEN** follow-up may proceed on a separate delivery and PR regardless of the original PR state.
- **WHEN** `.completed.json` exists
- **THEN** activation stops because the change is finally closed.

## Updated: workflow

Extend session management to distinguish preparing a reusable worktree from safely disposing of it, and preserve an association and checkout when unrelated active work is present. Preserve completion and delivery identity while releasing old associations; register the new change and branch when reusing a worktree.

- **WHEN** `session clean` finishes an open-PR hand-off
- **THEN** the worktree is available for reuse and the PR branch remains intact.
- **WHEN** `session close` disposes of a safely removable linked worktree
- **THEN** it performs any needed hand-off and preserves work and the primary worktree.
- **WHEN** `session new` reuses a prepared worktree
- **THEN** it checks out the new change branch and registers the updated association.

Sources: `story.md`, `requirements.md`, `acceptance.md`, and `design.md` in this change.
