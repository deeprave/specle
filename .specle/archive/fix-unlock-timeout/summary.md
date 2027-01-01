# Summary: Reliable lock release and timing

## Summary

Unlock now waits for the lock holder to exit before reporting success, including when signalling is unavailable. It reports failure only when the bounded wait expires without confirming exit.

## What changed

The wait uses the holder lifetime and a grace period, with a bounded fallback when expiry information is unavailable. Trace logging can report lock acquisition and hold timing while preserving normal command output.
