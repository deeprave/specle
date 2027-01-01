# Tasks

- [x] 1. Add focused failing regression tests for unlock waiting for confirmed holder exit, natural expiry after signalling failure, bounded failure and custom holder lifetimes, preserving existing contention safeguards.
- [x] 2. Implement bounded unlock waiting and holder identity/deadline handling; keep existing lock acquisition, expiry and ordering behaviour intact.
- [x] 3. Add focused tests and implement usable trace-level timing events for acquisition, timeout, release and expiry, including cross-process visibility, normal log configuration and unchanged PID-only output.
- [x] 4. Reconcile locking and project logging guidance with the implemented behaviour, including bounded-wait errors and the separate hard-lifetime risk.
- [x] 5. Run focused lock and logging regressions, applicable supported-platform checks, and the project quality gates; record limitations and timing evidence without inventing filesystem bounds.
