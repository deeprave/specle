# Requirements: Add Specle sync

## Context

Focused spec delivery deliberately includes only work belonging to that unit of work. Definitions, revisions, cancellations and archive moves for other specs can consequently remain local and drift from the shared Git history. An explicit inventory delivery operation can publish those records when no work is active, without mixing them into another spec’s delivery.

## Requirements

### 1. CLI workflow

1. Specle SHALL provide `specle sync` as a CLI command, not a skill, to synchronise pending spec inventory changes through Git and the configured project delivery model.
2. The delivery operation SHALL require that no active spec is selected and no sidecars are active in the current worktree; if either is active, it SHALL explain the blocking condition and leave inventory and Git state unchanged.
3. Before delivery, the command SHALL show the additions, revisions, cancellations and archive moves it proposes to include under `.specle/specs/` and `.specle/archive/`, so the user can inspect the scope.
4. The command SHALL commit only the intended records under those two directories and SHALL NOT include unrelated worktree or staged changes in its commit.
5. The command SHALL deliver the inventory commit through the configured project delivery model and respect its established branch, review, push and finalisation requirements.
6. When the operation cannot safely preserve unrelated changes or cannot determine and execute the configured delivery model, it SHALL report the obstruction without discarding or silently including unrelated work.
7. The operation SHALL preserve the semantic effect of additions, revisions, cancellations and archive moves, including the removal of the original tracked path when a record moves to the archive.
8. The command SHALL report the resulting delivery state, or clearly report when no inventory changes need synchronisation.
9. `specle sync --dry-run` SHALL list the inventory changes it would commit and the delivery actions it would take, including a push when applicable, without modifying files, the Git index, commits, branches or remote state. The dry run SHALL remain available when a spec or sidecar is active so it can inform an activation decision.
10. The dry-run output SHALL identify which pending inventory changes relate to a specifically activated spec, so activation can determine whether that spec needs synchronisation. The interface for selecting or identifying that spec is a design decision.

### 2. Activation awareness

1. Update `activate` to account for uncommitted spec inventory changes relevant to the spec being activated, using the sync dry-run information where appropriate.
2. Initially, apply this awareness to spike activation, including the planned worktree check for whether its definition is committed and present on the configured main branch. If the worktree prerequisite is unmet, inform the user and ask whether to continue, preserving the earlier decision about spike activation.
3. Keep the awareness suitable for later use when activation gains worktree support for other spec kinds, without implementing that broader activation capability in this change.
4. Account for overlap with the active `allow-define-spike` change: retain its ownership of the spike investigation and worktree activation workflow, and integrate with its existing behaviour if present rather than creating a second competing implementation.

### 3. Boundaries

1. Synchronisation SHALL be limited to spec inventory records in `.specle/specs/` and `.specle/archive/`; worktree-local selectors, sidecar registries and context are not inventory delivery artifacts.
2. Synchronisation SHALL NOT select or activate a spec, or treat inventory publication as completion of an active spec.
3. The CLI SHALL respect the project’s existing delivery and user-authorisation policies; it SHALL NOT infer a remote, branch or review workflow from an unrelated checkout.
4. The change SHALL be independently implementable. The planned `refactor-change-record` may provide a reusable `SpecRecord` loader if already available, but is not a prerequisite and its unimplemented design SHALL NOT constrain this change.

## Verification

Exercise the CLI and activation integration against disposable Git repositories with representative inventory additions, updates and archive moves; verify that dry runs have no side effects and can identify the relevant spike even when work is active; verify the active-work guards, selected delivery behaviour, and preservation of unrelated staged, unstaged and untracked work. Check configured delivery modes without performing unintended external writes. Run project quality gates.
