# Requirements: Spec reservations

## Requirement 1: Reserve work beyond one operation

1. A reservation SHALL identify its spec and holder and record sufficient acquisition evidence for inspection and release.
2. A conflicting actor SHALL stop and report the reservation; elapsed time alone SHALL NOT grant ownership or automatically reclaim it.
3. A holder SHALL be able to release its reservation, and an authorised user SHALL be able to direct explicit break or recovery.
4. Read-only inspection SHALL remain available unless an established workflow-specific safety rule requires otherwise.
5. Archival SHALL retain or restore the reservation when it fails and SHALL release ownership when archival succeeds.

## Requirement 2: Preserve scope and work

1. The design SHALL define reservation identity, storage, ownership and related change/sidecar scope without inferring unrelated membership.
2. Reservation conflict, release and recovery SHALL preserve affected records and local work and SHALL NOT silently take over, delete or fabricate a reservation.
3. The design SHALL address standalone worktrees and the proposed shared control-plane owner model without introducing an implicit dependency on a future change.

## Requirement 3: Verify behavior

1. Verification SHALL cover normal acquisition, conflict, release and user-directed recovery, and the availability of read-only inspection.
2. Verification SHALL cover supported related-spec and worktree arrangements and preservation of existing work.

## Requirement 4: Preserve local ignore exceptions

1. Specle SHALL retain its broad runtime ignore patterns while allowing existing user-authored negation rules to take effect according to Git ignore ordering.
2. Initialisation and update SHALL preserve user-authored ignore rules and their relative order.
