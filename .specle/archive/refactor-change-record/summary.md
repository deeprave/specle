# Summary: Shared spec records and lifecycle routing

## Summary

Specle now uses a shared, lazy spec record interface and a lifecycle graph to determine the next workflow action consistently across reports.

## Outcome

Spec information is read on demand, while a bounded process-local cache refreshes changed artifacts individually and coordinates concurrent async access.

## What changed

Spec discovery, artifact access and path handling use common interfaces. Lifecycle routing uses managed skill declarations, selection context and relevant artifacts. Planning and build guidance now preserves lifecycle stages and reconciles task progress correctly.

## Key decisions and limits

The cache is process-local. Expiry, eviction and explicit invalidation replace whole records; ordinary artifact changes refresh only the affected artifact.
