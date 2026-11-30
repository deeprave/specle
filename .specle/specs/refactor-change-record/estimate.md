# Estimate: Refactor change record

## T-shirt size

L

## Breakdown

Expect one reusable record/cache module, changes across state discovery, lifecycle and reporting consumers, and focused changes to tests and lifecycle metadata. Approximately six implementation slices are anticipated. Risks include preserving existing diagnostics and output while introducing lazy I/O, handling stale handles and eviction, and resolving next actions from metadata without a second lifecycle map.

## Confidence

Medium: the current lifecycle resolver hard-codes kind and selection rules, while the inventory graph currently retains only status-level edges.

## Recommendation

Design the cache ownership, artifact outcomes and lifecycle metadata integration before implementation. Keep existing work independent and preserve the current CLI contracts.

## Similar past work

`add-specle-changes-index` introduced shared state reporting and deterministic next actions; `consolidate-state-enums` centralised kind and status values.
