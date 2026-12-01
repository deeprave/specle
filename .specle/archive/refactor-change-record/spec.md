# Refactor change record

Specle currently reads `status.json` into a small `ChangeRecord`, but consumers have no common object for tasks, estimates, requirements, spec, and other change artifacts. Next-action logic is separate and cannot deterministically distinguish completed from unfinished build tasks without another artifact reader.

Refactor the existing representation into a reusable async `SpecRecord`. New records contain no file content; status, tasks, estimate, requirements, spec and other artifacts load lazily on access, recording their modification times after reading. Clearly distinguish missing, unreadable or malformed, and empty artifacts, but do not cache those outcomes; retry them on the next access. Provide a bounded internal LRU cache with a TTL and no user-facing tuning. On cache lookup, check previously accessed artifacts and refresh only those that changed, were created or deleted; a directory mtime change alone does not discard the record. TTL expiry, eviction, explicit invalidation, cache clearing or removal or movement of the spec itself can discard the entire record. Provide per-spec invalidation and whole-cache clearing, and document held-record behaviour. Cache identity distinguishes projects and active/archive locations; durable files remain authoritative.

The record provides a next-action operation using lifecycle state, kind, selection, and relevant artifacts. Use the existing lifecycle graph and skill metadata where they can express the decision, addressing gaps for kind, selection, and artifact-dependent actions rather than maintaining a competing lifecycle map. In particular, a readable task plan with no unfinished tasks leads a building normal change to `verify`; unfinished tasks lead to `build`. Missing, unreadable, malformed, or empty plans must not be mistaken for completed work, and checked boxes never imply a verified lifecycle state.

Use the common interface in existing listing and lifecycle consumers, preserving discovery, validation, and output contracts except for the intended next-action correction. Cache ownership, TTL, invalidated-handle behaviour, and artifact parsing details belong in design. The cache is process-local; no filesystem watcher or cross-process notifications are assumed. `consolidate-state-enums` and the listing change remain independent, without inferred dependencies.

Verification should cover lazy reads, artifact errors, LRU reuse and eviction, isolation, explicit invalidation, next-action decisions, and existing CLI behaviour.

`SpecRecord` owns spec discovery, status parsing and spec-related operations, exposing a centrally resolved root suitable for later support of an external Specle root. Status access is an async lazy method that handles errors internally. Artifact states use a string enum. A `Lifecycle` class encapsulates the graph and provides a graph-independent API for next-action resolution. Reporting uses valid installed lifecycle customisations, with packaged defaults when declarations are unavailable, without validating unrelated skills. An unset mtime alone does not establish a change or invalidate a record.

A selected normal change in `planned` proceeds through `build` after preparation, even if its task boxes are checked. Build reconciles the plan and lifecycle before handing off to verify.

The lifecycle graph is authoritative: `Lifecycle` builds it from managed skill declarations and uses it for routing, retaining status and kind constraints, owning and next skills, selection from current-change and current-sidecars, and relevant artifact conditions. Extend declarations as needed rather than maintaining hard-coded shortcuts. Lifecycle actions use the managed-skill string enum. Remove the unused lifecycle scope concept.

Make artifact access spec-specific and centralise artifact names and Specle paths behind a reusable root-based interface. Use packaged lifecycle declarations when the installed skills directory cannot be enumerated. Keep the previously agreed cache and error boundaries.

An active planned bugfix or refactor proceeds through `build`, including when its task plan is already checked.

Coordinate overlapping async tasks for both cache mapping and record artifact state so concurrent lookups cannot escape whole-record invalidation and in-flight reads cannot return stale data. Avoid nested non-reentrant lock acquisition.

`Lifecycle` derives an effective stage for a normal change recorded as planned from its required artifacts. Missing or invalid prerequisites route to the first needed step before build; this does not change the persisted status. S-sized changes skip design, and sidecars do not require estimate or design. `Lifecycle` obtains selection context internally from current-change and current-sidecars.

A change already in `building` does not return to preparation because an earlier artifact is missing. When a planning skill repairs a prerequisite for planned work, it preserves the recorded planned status.
