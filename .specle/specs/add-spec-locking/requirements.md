# Requirements

## Requirement 1: Coordinate short-lived mutations

**User Story:** As a maintainer or agent, I want a brief operation lock while a workflow changes mutable state, so a concurrent actor can wait, re-read, and retry rather than acting on stale observations.

### Acceptance Criteria

1. The locking model SHALL define a scoped temporary lock for a named spec and any explicitly included related specs.
2. A workflow encountering a temporary lock SHALL identify the holder or operation when available, wait only according to the documented bounded policy, then re-read authoritative state before retrying.
3. A temporary lock SHALL not grant durable ownership, survive as a substitute for lifecycle state, or authorise a concurrent actor to take over on timeout.
4. Interrupted acquisition, mutation and release SHALL leave enough observable state to diagnose the first incomplete phase without moving or discarding user work.

## Requirement 2: Reserve work for longer-lived ownership

**User Story:** As a maintainer, I want a durable reservation/read-only state when a spec is actively owned, so other actors do not silently mutate or deliver the same work.

### Acceptance Criteria

1. The model SHALL define a durable reservation with stable holder identity, acquisition evidence, release semantics and explicit user-directed break/recovery.
2. A conflicting actor SHALL stop and report the reservation; elapsed time alone SHALL not reclaim it.
3. The model SHALL define how linked delivery groups and sidecars are reserved, released and validated without inferring unrelated membership.
4. Read-only inspection SHALL remain available unless a workflow-specific safety rule requires otherwise.

## Requirement 3: Apply one coherent protocol across workflow scopes

**User Story:** As a Specle user, I want locking semantics that remain intelligible across ordinary local workflows and the future shared control plane.

### Acceptance Criteria

1. The design SHALL distinguish standalone primary-worktree coordination from control-plane-backed cross-worktree reservations.
2. The protocol SHALL identify which operations require temporary locking, durable reservation checks, both, or neither.
3. `pause-spec`, activation/resume, completion/archive, release and applicable bulk operations SHALL have explicit coordination routes or documented deferral boundaries.
4. Existing lifecycle, selector, sidecar, delivery and archive semantics SHALL remain unchanged unless an accepted locking decision explicitly changes them.

## Requirement 4: Make recovery deliberate

**User Story:** As a maintainer, I want contention and interruption to be diagnosable, so I can choose a safe recovery action rather than lose work.

### Acceptance Criteria

1. The implementation SHALL report lock scope, mode, holder when known, observed phase and the safe next action.
2. It SHALL never silently force-break, overwrite, delete, or fabricate a lock/reservation.
3. User-directed recovery SHALL preserve affected records and local work until the requested action is confirmed complete.
4. Tests SHALL cover contention, interrupted operations, stale metadata, linked groups, standalone worktrees and control-plane-bound worktrees.
