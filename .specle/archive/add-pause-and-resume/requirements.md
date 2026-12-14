# Requirements

## Requirement 1: Suspend active work without changing its lifecycle status

**User Story:** As a maintainer, I want to suspend selected work at any recorded status while its spec remains active and unarchived, so I can leave the primary checkout on its configured default branch without losing work or its lifecycle route.

### Acceptance Criteria

1. `pause-spec` SHALL support selected normal work at any recorded status while the selected spec remains active and unarchived. Spikes retain their existing progress-pause workflow.
2. Pause SHALL NOT change `status.json`. The presence of `.specle/specs/<name>/.paused.json` SHALL authoritatively indicate suspension and make `activate` the next action.
3. Pause SHALL prepare `.pause.json` as temporary recovery data, atomically rename it to `.paused.json` only after the represented state is established, and change markers only during pause/resume recovery.
4. A marker SHALL record the unchanged lifecycle status, primary-worktree identity, branch/base/head evidence, recovery phase, parent-sidecar membership, and `stash_ref`. The parent marker SHALL own the exact protected ref when one exists; every associated sidecar marker SHALL record `stash_ref: null`. A parent `stash_ref` SHALL be `null` for a clean no-stash pause.
5. Changed work SHALL be preserved in an exact protected ref, never an anonymous or ordinal stash. Pause shall inspect all local changes and stop without mutation when selected parent-and-sidecar work cannot be safely separated from unrelated work.
6. After all parent-and-sidecar markers and optional refs are established, pause SHALL clear `current-change` and `current-sidecars`, then return the primary worktree to its configured default branch without reset or force operations.

## Requirement 1a: Cancel without resuming

Explicit cancellation SHALL handle an active or paused, unarchived change without requiring activation. Identify its related work using pause-like preservation; ask the user to resolve any ambiguity between related and unrelated work before removal. Preserve sidecar specs and plans, reset each affected sidecar to defined with all lifecycle progress including first_build_at cleared, and unlink it so it can be independently activated. Remove the change-owned stash or protected ref, change branch when present, dependency and sidecar links, other pause recovery data and .paused.json. Preserve unrelated work. Archive the cancelled change only after the required cleanup succeeds.

## Requirement 2: Suspend materially started sidecars with their parent

**User Story:** As a maintainer, I want associated sidecars that have materially started to pause with their selected parent, so shared work cannot be separated ambiguously.

### Acceptance Criteria

1. Build SHALL record `first_build_at` only upon first entry to `building` and preserve it across later lifecycle changes and revisions.
2. `.specle/current-sidecars` SHALL be the sole authority for locally active sidecars. The paused parent-and-sidecar set SHALL contain the selected parent and every registered sidecar with its own numeric `first_build_at`. The selected parent does not require `first_build_at`.
3. A change marker SHALL list its suspended sidecars in `sidecars`. Each associated sidecar marker SHALL identify its singular `change`; it SHALL NOT encode or validate sibling sidecars. Do not use `members` or a self-parent representation.
4. Pause SHALL remove every registered sidecar without `first_build_at` from local activity. It remains outside the paused parent-and-sidecar set and may later be explicitly activated.
5. Incomplete or inconsistent parent-sidecar markers, refs, member kinds, or started-sidecar evidence SHALL stop resume for user-directed repair; partial restoration is prohibited. The marker is the frozen recovery snapshot after pause clears the registry.
6. A parent marker and each sidecar it names SHALL agree on `worktree`, `branch`, `pause_base`, `head`, and `phase`. Parent-only ref ownership SHALL be validated separately.
7. The first build of a sidecar SHALL establish its change-sidecar relationship when one applies. That relationship is historical delivery-linking metadata only and SHALL NOT determine local activity, pause membership, or resume membership.
8. `activate <sidecar>` for a paused sidecar SHALL detach that sidecar: remove its marker and its entry in the change’s paused-sidecar list, record its detachment for recovery, and resume it fresh without reading or applying the former parent ref. Remove the old historical delivery link from the change status when that status is restored. The parent remains paused.
9. An associated sidecar marker SHALL retain its own saved status and a fresh starting spec so that `activate <sidecar>` can recreate a fresh pre-activation record without reading or applying the change's ref, even when the sidecar files are held in that ref.
10. Detachment SHALL record the sidecar name in the change marker for later recovery. When the change resumes, preserve separately developed sidecar work and resolve conflicts in its favour, including preserving any new ignored sidecar pause marker. Inspect overlapping changes even when Git merges without a textual conflict.
11. Without an active selected change, at most one sidecar SHALL be registered. A second sidecar activation SHALL stop without replacing or adding registry entries. Activating a change while one sidecar is registered SHALL remain possible and SHALL NOT itself create an association.

## Requirement 3: Resume exactly the suspended parent and sidecars

**User Story:** As a maintainer, I want `activate <spec-name>` to restore a suspended parent and its sidecars from the primary default-branch checkout, so it returns to exactly its prior lifecycle route.

### Acceptance Criteria

1. Activation SHALL check `.paused.json` before ordinary preflight. `activate <parent>` SHALL recover the parent’s complete remaining sidecar list. `activate <sidecar>` SHALL detach that member before ordinary sidecar activation.
2. Pause and resume SHALL be supported only in the primary worktree owning the configured default branch. Alternate-worktree support is deferred to `support-control-plane`, without creating a dependency.
3. Remote models SHALL refresh and rebase onto current `origin/main`; local models SHALL use the configured local default branch. A pause-time base is diagnostic evidence only.
4. Resume SHALL rebase non-default contexts before applying recorded exact protected refs. A default-branch context does not require rebase; no-ref markers resume without stash application.
5. Rebase and ref-application conflicts SHALL remain for explicit user resolution, abort or user-directed restart. Resume SHALL never reset, force-switch, discard, auto-resolve, reapply, or silently select an alternate branch, ref or sidecar.
6. A clean pause with no protected ref SHALL use the authoritative marker and recorded branch or head for discovery and recovery; it SHALL NOT reject suspension because the default branch has a different or missing status record.
7. Recovery SHALL restore the existing lifecycle status without any activation-status allowlist, then continue its appropriate lifecycle action. An active, unarchived `complete` change SHALL continue unfinished completion; archived specs SHALL NOT be activated.
8. When a recorded protected ref is missing, resume SHALL stop as unrecoverable, prominently warn that the previous saved work is lost, and restart the change as a brand new spec rather than silently treating it as resumed.
9. After parent recovery, resume SHALL remove markers and the retired parent ref, restore the selector and register its recovered started sidecars while preserving any sidecar already active, then continue unchanged lifecycle routes. After sidecar detachment, the parent remains paused and only the detached sidecar resumes independently.

## Requirement 4: Report and recover suspension deliberately

**User Story:** As a maintainer, I want suspended normal work to be visible and recoverable without confusing it with a paused spike.

### Acceptance Criteria

1. Every applicable CLI surface and lifecycle owner SHALL recognise `.paused.json` normal work as suspended: it SHALL either render or route it to `activate`, or issue an explicit no-mutation suspension diagnostic. This remains distinct from spike `status: paused`.
2. Other lifecycle owners SHALL explicitly reject or route suspended normal work without discarding marker evidence.
3. Marker data is internal management data. Malformed, stale or inconsistent data SHALL yield concrete diagnostics and user-directed repair, selection, conflict handling, abandon or restart; it SHALL not be silently replaced.
4. Protected refs remain discoverable through parent-sidecar markers until restoration or explicit disposal. Locking is deferred to `add-spec-locking`; this change SHALL not invent a lock protocol.
5. Tests SHALL cover clean and stashed suspension, atomic marker publication, parent-sidecar selection, unbuilt-sidecar release, primary-worktree scope, fresh-target rebase, conflicts, marker diagnosis, selector/registry recovery and unrelated-work preservation.
6. The `specle` CLI and every other applicable CLI surface SHALL render suspension only for a semantically valid normal marker; invalid marker semantics SHALL produce an explicit no-mutation diagnostic rather than an activation route.
7. `specle spec <name> --status` SHALL render valid marker-backed suspension and the same explicit diagnostic for invalid marker semantics rather than exposing only the underlying durable lifecycle state.
8. Every applicable CLI reporting surface SHALL apply complete parent-sidecar validation before rendering suspension or an activation route. An invalid parent-sidecar marker SHALL produce an explicit no-mutation diagnostic. This decision SHALL use one shared reporting helper rather than duplicated per-command validation logic.
