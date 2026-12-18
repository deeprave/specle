# Proposed capability changes: Shared Specle control plane

## Updated: Worktree hand-off context

Resolve optional context from the shared control directory and coordinate each update through `specle lock --context`, rereading before mutation. Preserve its existing optional, non-authoritative hand-off role.

- **WHEN** sessions update shared context, **THEN** they use the common short lock and preserve unrelated updates.

## Updated: Spec operation locking

Resolve shared spec, collection and context locks against the control directory. Add `--context` to the existing lock protocol and ordering; retain existing timeout and unlock semantics.

- **WHEN** worktrees share a control directory, **THEN** their operations contend on the same relevant locks.

## Updated: Spec reservations

Resolve per-spec reservation records through the shared control directory while skills retain ownership of reservation identity and updates.

- **WHEN** a new session starts a spec, **THEN** the opener checks the reservation and the new session rechecks and acquires it using its own identity.

## Updated: Isolated sessions

Store session associations in ignored `sessions/<spec>.json` files, enforce one association per spec and worktree, and register the main session during activation. A new worktree receives an absolute control-directory binding before its own activation. Linked sidecars share their change's session association; standalone sidecars have their own.

- **WHEN** a worktree session activates a change or standalone sidecar, **THEN** its association is available in the shared registry.
- **WHEN** an operation traverses session records, **THEN** it holds the shared session registry lock for the traversal.
- **WHEN** its spec is paused, completed or cancelled, **THEN** the association remains available until `session clean` removes it.
- **WHEN** `session clean` handles an unneeded main-worktree association, **THEN** it removes only the association and leaves the checkout intact.

## Updated: Delivery and completion; Capability records; Spec inventory and status

Resolve authoritative records and Git operations through the control directory. Completion applies agreed capability changes and can fully complete an out-of-worktree change without an additional spec commit; `syncspecs` archives specs and synchronises records in the control-directory repository.

- **WHEN** shared work completes, **THEN** `syncspecs` handles its archival and synchronisation according to the delivery workflow.

## Updated: Spec lifecycle and planning; Managed skill distribution

Resolve shared records consistently throughout CLI and managed skills while preserving worktree-local selection. Install and update the necessary ignore rules and managed guidance.

- **WHEN** a worktree uses a shared control directory, **THEN** its lifecycle operations address shared authoritative records and its own local selectors.

Sources: `spec.md`, `requirements.md`, `design.md`, `tasks.md`, and the current capability records.

## Updated: Spec inventory and status

- **WHEN** an unarchived change or sidecar is cancelled, **THEN** its next action is `syncspecs`; when complete, its next action is `complete` until `.completed.json` exists and `syncspecs` thereafter. A paused record retains pause precedence.
- **WHEN** a change has known concurrent sidecars, **THEN** its inventory dependency context includes them without altering stored dependencies.

- **WHEN** `syncspecs` operates on a separate control checkout, **THEN** it follows the configured delivery model, including its starting-branch requirements and branches and PRs when required.

- **WHEN** a linked worktree uses separate Git metadata, **THEN** its manually configured binding identifies the shared control directory.

## Updated: Review follow-up and shared paths

- **WHEN** review follow-up remains outstanding, **THEN** its next action is `resolve` before `commit`, including incomplete accepted dispatches without pending replies.
- **WHEN** a control-directory binding is empty, **THEN** it follows the missing-binding fallback.
- **WHEN** shared records live outside the worktree, **THEN** paused status recovery and duplicate-location diagnostics use the appropriate resolved locations.

## Updated: Completion, pause recovery and shared runtime

- **WHEN** final delivery has succeeded, **THEN** `complete` writes ignored `.completed.json`, making the complete spec eligible for `syncspecs`; cancellation remains independent.
- **WHEN** a shared spec is paused, **THEN** ref checks use its recorded worktree repository and status recovery supports separate control and worktree repositories.
- **WHEN** Specle changes a control or local `.gitignore`, **THEN** it locks, rereads and updates that file in place while preserving user rules.
- **WHEN** a main-worktree spec is paused, **THEN** session cleanup retains its association.
