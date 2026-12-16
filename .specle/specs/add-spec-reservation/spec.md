# Add spec reservations

## Problem

A short operation lock coordinates a bounded mutation but does not indicate who owns ongoing work after that operation finishes. Specle needs a separate, durable reservation concept so a spec can be reserved or treated as read-only for other actors without conflating reservation with transient locking or lifecycle status.

## Intended outcome

Define and implement user-visible spec reservations with an identifiable holder, explicit acquisition and release, conflict reporting, and user-directed break or recovery. Reservations do not expire merely because time passes. Read-only inspection remains available unless an established workflow requires otherwise.

## Scope and boundaries

- Determine reservation storage, record format, identity, ownership, scope, management commands, and supported workflow integration through the later design discussion; do not assume a format or implementation.
- Examine related changes and sidecars without inferring unrelated membership. Determine how reservation ownership interacts with independently active and jointly delivered work.
- Consider the proposed `support-control-plane` owner and reservation model without assuming implementation order or creating an implicit dependency.
- Preserve existing work and records during contention and recovery. Do not silently take over, remove, or fabricate a reservation.
- Short-lived operation locks are separate work in `add-spec-locking`; neither concept by itself establishes the semantics of the other.

## Verification direction

Verify reservation acquisition, ownership and conflict reporting, explicit release and user-directed recovery, retained read-only inspection, related-spec scope and compatibility with supported worktree arrangements.
