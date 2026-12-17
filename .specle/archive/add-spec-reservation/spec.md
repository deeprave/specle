# Add spec reservations

## Problem

A short operation lock coordinates a bounded mutation but does not indicate who owns ongoing work after that operation finishes. Specle needs a separate, durable reservation concept so a spec can be reserved or treated as read-only for other actors without conflating reservation with transient locking or lifecycle status.

## Intended outcome

Define and implement user-visible spec reservations with an identifiable holder, explicit acquisition and release, conflict reporting, and user-directed break or recovery. Reservations do not expire merely because time passes. Read-only inspection remains available unless an established workflow requires otherwise.

## Scope and boundaries

- Preserve user-authored `.specle/.gitignore` exceptions while retaining the broad runtime ignore patterns.
- Store each reservation in a fixed-name, Git-ignored JSON file inside its spec directory. Skills manage reservations using information available to the session; the Specle CLI does not own or populate reservation records.
- Identify the owning session and its participating agents. Agents delegated by that session participate by default; a separate session launched for another change has its own ownership.
- Archive completion releases ownership only when archival succeeds; if archival fails, retain or restore the reservation for the active spec.
- A conflicting activation stops and informs the user, who may explicitly override the reservation and take ownership, including when resuming paused work. Retain the reservation while paused. Resumption by its owner continues normally; another session requires explicit user-directed takeover.
- Use a host-provided session identifier when available; otherwise generate one for the session and pass it to delegated agents. Separate sessions have separate identities.
- Examine related changes and sidecars without inferring unrelated membership. Determine how reservation ownership interacts with independently active and jointly delivered work.
- Consider the proposed `support-control-plane` owner and reservation model without assuming implementation order or creating an implicit dependency.
- Preserve existing work and records during contention and recovery. Do not silently take over, remove, or fabricate a reservation.
- Short-lived operation locks are separate work in `add-spec-locking`; neither concept by itself establishes the semantics of the other.

## Verification direction

Verify reservation acquisition, ownership and conflict reporting, explicit release and user-directed recovery, retained read-only inspection, related-spec scope and compatibility with supported worktree arrangements.
