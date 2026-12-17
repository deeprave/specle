# Proposed capability changes

## Added: Spec reservations

A spec reservation records its owning session and participating agents in an ignored record within the spec. The owner can authorise its delegated agents; a separate session has separate ownership. Reservations do not expire.

### Scenario: Acquire and delegate

- **WHEN** a session starts reserved work and no conflicting reservation exists
- **THEN** it acquires the reservation and passes its identity to delegated agents
- **AND** delegated participation ends when the delegated work ends

### Scenario: Conflict and takeover

- **WHEN** a different session encounters an existing reservation
- **THEN** it reports the holder and stops unless the user directs takeover
- **AND** it rereads the record under the short operation lock before changing ownership

### Scenario: Retain paused ownership

- **WHEN** reserved work is paused
- **THEN** its reservation remains until the owner releases it or the user directs takeover

### Scenario: Read and finish

- **WHEN** another actor inspects a reserved spec
- **THEN** read-only inspection remains available
- **WHEN** work is completed or cancelled
- **THEN** the associated reservation is released only after successful archival
- **AND** if archival fails, the active spec retains or regains its exact reservation before the operation locks are released

## Updated: Spec lifecycle and planning

Apply reservation ownership checks at lifecycle mutation boundaries, including activation and resume. Keep pause status and reservation ownership distinct.

## Updated: Isolated sessions

A separately opened session owns its own reservation identity and does not inherit another session's ownership merely because it was opened from that session.

Source: `add-spec-reservation` specification and design.

## Updated: Managed skill distribution

- **WHEN** initialisation or update applies runtime ignore patterns to an existing `.specle/.gitignore`
- **THEN** existing user-authored exceptions retain their intended Git precedence and user rules retain their relative order.
