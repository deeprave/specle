# Estimate: Short-term spec operation locks

## T-shirt size

**L** — this requires a holder process with a cross-platform lifecycle, blocking multi-lock acquisition, an asynchronous CLI handshake, process signalling, a hard expiry and integration tests involving independent processes.

## Breakdown

- New files: approximately 2–4 implementation and integration-test files.
- Modified files: approximately 5–9 CLI, ignore-inventory, skill-guidance and documentation files.
- Estimated tasks: 8–10 test-first slices.
- Risks: preserving a stable OS lock file, reporting success only after acquisition, avoiding orphaned or prematurely exiting holders, Windows process semantics, concurrent acquisition ordering, and callers exceeding the hard lifetime.

## Confidence

**Medium.** `filelock` and the async CLI are established, but the detached-process handshake and platform-specific unlock behavior require executable validation.

## Recommendation

Design and implement the short-term mechanism independently of reservations and control-plane work. Exercise real subprocess coordination on supported platforms. Keep the hard-expiry contract explicit: callers must finish within the selected duration.

## Similar past work

- `session_registry.py` uses `AsyncFileLock` with a preserved lock file for cross-process registry mutation.
- `add-pause-and-resume` deferred general operation locking.
