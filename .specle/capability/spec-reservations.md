# Capability: Change reservations

A change reservation records its owning session and participating agents in an ignored record within the change. The owner can authorise its delegated agents; a separate session has separate ownership. Reservations do not expire.

## Requirement: Reserve ongoing change work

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

- **WHEN** another actor inspects a reserved change
- **THEN** read-only inspection remains available
- **WHEN** work is completed or cancelled
- **THEN** the associated reservation is released only after successful archival
- **AND** if archival fails, the active change retains or regains its exact reservation before the operation locks are released

Source: `add-spec-reservation` in `.specle/archive/`.

### Scenario: Share a reservation

- **WHEN** a new session starts work using a shared control directory
- **THEN** the opener checks the target reservation and the new session rechecks and acquires it with its own identity
