# Capability: Change operation locking

## Purpose

Coordinate bounded updates to Specle records across participants sharing a control directory.

## Requirement: Coordinate short-term change mutations

### Scenario: Acquire and release change locks

- **WHEN** a participant requests one or more change locks
- **THEN** Specle waits up to the requested acquisition timeout, obtains the locks in order, and returns the holder PID after acquisition
- **AND** the holder releases the locks on explicit unlock or after the requested hard lifetime, which defaults to 30 seconds

### Scenario: Coordinate collections

- **WHEN** a participant requests an exclusive changes, archive, or capability collection lock
- **THEN** Specle acquires collection locks in a fixed order before individual change locks
- **AND** an individual change lock holds its collection lock shared for the duration of acquisition and ownership

### Scenario: Expand an operation

- **WHEN** an operation needs a different lock set or lock mode
- **THEN** it releases the whole set, reacquires the required set in order, and rereads protected state

### Scenario: Coordinate skills and selection

- **WHEN** a skill performs a bounded change, archive, or capability operation
- **THEN** it uses the relevant short locks and releases them before user interaction, external operations, long-running work, or another skill
- **AND** a workflow that checks and updates the current-change selector holds the exclusive changes collection lock and rereads affected records

### Scenario: Maintain collection directories

- **WHEN** Specle is initialised or updated
- **THEN** the inventory collection directories exist
- **AND** lock acquisition creates missing requested collections in an existing runtime

### Scenario: Remove obsolete lock files

- **WHEN** sync commits inventory changes
- **THEN** it holds the relevant collections exclusively and removes obsolete individual lock files while protected

The lock files are ignored stable siblings of change directories. Their presence does not indicate lock ownership. A hard lifetime does not provide rollback or a durable reservation.

Source: `add-spec-locking` in `.specle/archive/`.

### Scenario: Coordinate shared context and ignore files

- **WHEN** a session updates shared context
- **THEN** it holds the context lock, rereads and applies its update
- **WHEN** Specle updates a control or worktree-local `.gitignore`
- **THEN** it locks that file, rereads and updates it in place while preserving user rules

### Scenario: Protect migration and cleanup

- **WHEN** update checks selectors or migration changes a record
- **THEN** the operation acquires the applicable short locks and rereads protected state before mutation
- **AND** one-off local-to-shared conversion assumes exclusive local use and does not lock local records or shared change collections for the transfer
- **WHEN** sync archives a change
- **THEN** it releases individual change locks before checking and removing the obsolete change lock under exclusive collection locks

## Requirement: Confirm lock-holder exit and trace timing

Unlock requests holder termination and waits for process exit. If signalling fails, it waits for natural exit up to a bounded deadline based on the configured holder expiry, then reports a failure if exit cannot be confirmed.

Trace-level events describe lock acquisition, timeout, release and observed expiry, with lock details, configured timeouts and measured durations. Normal CLI output remains unchanged; a standard log file can retain detached-holder expiry events.

Source: `fix-unlock-timeout`.
