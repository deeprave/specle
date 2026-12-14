# Add spec locking

## Problem

Specle workflows increasingly read and mutate the same durable spec records, local selectors and registries, branches, delivery evidence and archive state. The current workflows rely on careful re-reading and recoverable operations, but they do not share a general mechanism to coordinate concurrent actors. `support-control-plane` describes non-expiring ownership reservations for bound worktrees, while `add-completeless-support` already defers broader operation coordination to an intended lock protocol that does not yet exist.

## Intended outcome

Provide a coherent locking model for Specle-managed work that supports both short-lived mutation coordination and explicit longer-lived reservations without conflating their purpose.

The model must support a temporary, scoped lock that tells another actor to wait briefly, re-read current state and retry safely. It must also support a durable reservation/read-only state that identifies a holder and requires another actor to stop until the holder releases it or an authorised user explicitly breaks it. The design will establish which workflows require which protection, what scope a lock covers for a normal spec and its related sidecars, and how standalone and future shared-control-plane worktrees use the same concepts.

## Scope

- Define lock identities, scopes, ownership/holder information, acquisition, release, observation, contention and recovery semantics.
- Distinguish transient operation locks from durable reservations and define whether they share storage or implementation.
- Establish safe retry behaviour: wait briefly only for a transient lock, re-read state after release, and never treat elapsed time as authority to take over a durable reservation.
- Specify user-directed diagnosis and break/release handling for stale or unavailable locks.
- Identify affected workflows, including activation, pause/resume, completion/archive, release, bulk operations, sidecars and future control-plane operations.
- Reconcile the proposed protocol with `support-control-plane` reservations without assuming either change is implemented first.

## Boundaries and open design questions

- This definition does not select a lock-file format, database, registry, TTL, timeout, or cross-process implementation. Those choices require design discussion after activation.
- It must not silently introduce a distributed locking system, lock every read-only operation, or turn ordinary lifecycle state into a reservation.
- It does not make `add-pause-and-resume`, `add-release-kind`, or `add-completeless-support` depend on implementation order. Those specs may record deferred coordination needs, but remain independently planned.
- It must determine how a primary-worktree-local lock model evolves under the future shared `support-control-plane` without assuming ignored local runtime files are portable.

## Verification direction

Exercise successful acquisition and release, same-holder re-entry where supported, contention, brief-wait/re-read retry, unavailable holders, user-directed forced break, recovery after interrupted mutation, linked parent/sidecar scope, standalone worktrees and control-plane-bound worktrees. Verify affected workflows fail safely without moving user work or fabricating ownership. Run the project quality gates after implementation.
