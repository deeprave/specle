# Proposed capability changes

## Modified: Spec lifecycle and planning

### Requirement: Suspend and resume normal work

Selected normal work may be suspended at any recorded status while its spec remains active and unarchived, without changing its lifecycle status.

- **WHEN** an active, unarchived change is paused at any recorded status, including `complete`
- **THEN** activation restores that status and continues its existing workflow; an active `complete` change continues unfinished finalisation

#### Scenario: Suspend a selected parent and its sidecars

- **WHEN** `pause-spec` runs in the primary worktree for selected normal work
- **THEN** Specle publishes per-member `.paused.json` markers with complete recovery evidence and `stash_ref` as either the exact protected ref or `null` for a clean pause, clears local activity and returns to the configured default branch

- Pause and recovery are supported only in the primary worktree. Alternate-worktree support and detection are deferred to `support-control-plane`.

#### Scenario: Resume a suspended parent and its sidecars

- **WHEN** `activate <parent>` finds a complete parent marker and its listed sidecar markers in the primary default-branch worktree
- **THEN** Specle refreshes the current target, applies only the parent-owned optional ref, reinstates the remaining local activity and continues unchanged lifecycle routes

- **WHEN** a clean pause has no protected ref and the default branch has a missing or different status
- **THEN** the marker and recorded branch remain authoritative, the branch is restored and rebased, and the unchanged lifecycle route continues without a status allowlist

- **WHEN** a recorded protected ref is missing
- **THEN** resume fails unrecoverably, prominently reports that the saved work is lost, and the change restarts as a brand new spec rather than silently resuming

- **WHEN** `activate <sidecar>` names a sidecar of a paused parent
- **THEN** Specle detaches that sidecar, removes its marker and entry from the parent sidecar list, records it as detached for the parent's later recovery, and recreates the sidecar fresh using its own marker without reading or applying the parent-owned ref. Its historical delivery link is removed from the parent status after recovery

- **WHEN** the parent is resumed after a detached sidecar was separately developed
- **THEN** Specle preserves the sidecar's separate work and current marker, resolves conflicts in its favour, and checks overlapping changes even without a textual conflict

- **WHEN** an active change is explicitly cancelled, including while paused
- **THEN** cancellation inspects and removes related work, stash, branch, links and pause data, preserves unrelated work and resets sidecars to defined while retaining their specs and plans, then archives the change; cancelled status is durable before the final recovery record is removed, and ambiguous mixed work is resolved with the user

## Modified: Sidecar work

### Requirement: Suspend materially started sidecars together

Change markers list `sidecars`; associated sidecar markers name their singular `change` and contain their own saved status and starting spec. Without an active change, at most one sidecar may be registered. Activating a change remains possible without establishing an association by activation alone.

- **WHEN** a sidecar registered in `current-sidecars` has `first_build_at` when its parent pauses
- **THEN** the parent records it in its sidecar list and it resumes with the parent; the registry is the sole local activity and membership authority

- **WHEN** a registered sidecar lacks its own `first_build_at`
- **THEN** pause removes it from local activity, leaving it outside the paused parent-and-sidecar set for later explicit activation

- **WHEN** a sidecar enters Build for the first time
- **THEN** Specle records `first_build_at` and creates any applicable change-sidecar relationship as historical delivery-linking metadata, which does not control activity or pause/resume membership

## Modified: Spec inventory and status

### Requirement: Report suspended normal work

- **WHEN** a normal spec has `.paused.json`
- **THEN** Specle renders it as suspended with `activate` as next action, distinct from a paused spike

- **WHEN** a marker is malformed, stale or incomplete
- **THEN** Specle reports a concrete recovery diagnostic and preserves the marker for user-directed repair

- **WHEN** a marker is locally valid but its parent-sidecar set is incomplete or inconsistent
- **THEN** `spec --status`, `specs`, and `status` use shared parent-sidecar validation to report a no-mutation diagnostic instead of suspended work or an activation route

- **WHEN** any applicable managed skill or CLI surface encounters marker-backed suspension
- **THEN** it either renders or routes suspended work to `activate`, or issues an explicit no-mutation suspension diagnostic

## Deferred: Cross-operation locking

Lock coordination for pause, resume and other bulk spec operations is deferred to `add-spec-locking`; this capability does not introduce a lock format or ownership protocol.
