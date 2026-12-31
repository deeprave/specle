# Proposed capability changes

## Updated: Change operation locking

Update the acquire and release requirement and scenario to require that unlock waits for the identified holder to exit, with a bounded deadline based on its configured expiry and a suitable grace period. A failed signal does not cause immediate failure: wait for natural expiry, then report an actionable non-zero error only if exit cannot be confirmed by the deadline. Preserve acquisition ordering, contention and hard-lifetime semantics.

### Scenario: Confirm holder exit

- **WHEN** unlock is requested for a lock holder
- **THEN** it requests termination and reports success only after confirming that holder has exited

### Scenario: Signalling is unavailable

- **WHEN** unlock cannot signal the holder
- **THEN** it waits within the bounded deadline for natural exit and reports a clear error if exit cannot be confirmed

### Scenario: Trace lock timing

- **WHEN** trace logging is enabled and a lock operation runs
- **THEN** trace events describe lock type and operation, outcome, configured timeouts, acquisition duration and known hold duration without changing the PID-only standard output contract

Source: `fix-unlock-timeout/story.md`.
