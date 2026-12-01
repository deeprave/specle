# Requirements: Refactor change record

## Why

Specle already represents each discovered change as a `ChangeRecord`, but the current object contains only its name, directory, parsed `status.json`, and archive flag. `read_change_state` constructs a snapshot from those records, while lifecycle code separately derives a next action from the record and selection. There is no shared API for reading or interpreting a change's task plan, estimate, requirements, or specification. Consumers that need those artifacts must rediscover and parse them independently.

Provide a reusable asynchronous spec-record module and a common cache-managed interface. A newly obtained record contains no file content; status and all other artifacts are loaded only when requested. The cache must be bounded, expire entries by TTL, check filesystem freshness and support explicit invalidation.

## Scope and boundaries

- Refactor the existing change-state reader and lifecycle consumers into a shared module and `SpecRecord` interface, renaming the current `ChangeRecord` rather than introducing an unrelated parallel representation.
- Support status, tasks, estimate, requirements, and spec through the common record interface; include design and other existing change artifacts where needed by actual consumers. Keep narrative artifacts as text unless a consumer needs a parsed interpretation.
- Preserve the existing validation, selection, active/archive discovery, and diagnostic contracts except where the requested artifact-aware next action deliberately makes the result more precise.
- Cache state is process-local and disposable. Durable change artifacts and lifecycle policy remain authoritative; a cache is not a new state store or a reason to infer that work is verified or complete.
- `consolidate-state-enums` and the currently selected changes-listing work are independent changes. This definition does not assume either has been implemented or require either as a prerequisite.
- Filesystem access follows the project's async and AnyIO conventions. Do not introduce worker-thread wrappers for synchronous filesystem operations.

## Requirements

### 1. Provide a common lazy-loaded change record

**User story:** As a Specle consumer, I want one representation of a change so I can access its artifacts without implementing another change reader.

1. THE system SHALL provide a reusable module and `SpecRecord` class representing a spec's stable name, project and active-or-archived location.
2. WHEN a record is initially obtained, THE record SHALL contain no file content, including status. Consumers that need validated status SHALL load and validate it lazily.
3. WHEN a consumer requests status, tasks, estimate, requirements, or spec, THE record SHALL load that artifact asynchronously on demand and record its filesystem modification time after reading. Reuse successful, nonempty and valid results until invalidated, expired or evicted; do not cache missing, empty, malformed or unreadable outcomes, so the next access retries the read.
4. THE interface SHALL support the other existing change artifacts needed by its consumers without requiring each consumer to implement its own filesystem reader.
5. THE record SHALL distinguish an absent artifact, an unreadable or malformed artifact, and an artifact that exists but is empty. An unreadable or malformed artifact SHALL provide an actionable failure or diagnostic rather than being silently treated as empty or missing.
6. WHEN consumers read changes, THE shared interface SHALL preserve safe change-name validation, duplicate-name detection, explicit selection, and the existing distinction between active and archived records.

### 2. Manage records through a bounded LRU cache

**User story:** As a Specle consumer, I want to reuse records safely and invalidate them after changes so that cached data remains useful without becoming an unbounded or misleading source of state.

1. THE module SHALL expose a common interface for obtaining change records and managing the record cache.
2. WHEN the same change is requested again while its entry is retained and valid, THE cache SHALL reuse its record and its previously loaded artifacts.
3. THE cache SHALL have an internal bounded capacity and SHALL evict least-recently-used entries when capacity is exceeded. Capacity SHALL NOT be a user-facing configuration option. Cache entries SHALL expire after an internal TTL.
4. THE cache SHALL distinguish records from different project roots and active or archived locations so a lookup cannot return another project's or location's state.
5. THE interface SHALL support invalidating a specific change and clearing the cache. WHEN a consumer reports that a change's status or artifacts were created, edited, deleted, or moved, subsequent access SHALL not silently return the invalidated cached state.
6. THE design SHALL specify how a previously obtained record handle behaves after invalidation or eviction, including how it avoids silently presenting invalidated artifacts as current.
7. WHEN fetching a cached record, THE cache SHALL check the spec directory modification time and the modification times of previously accessed files. If an accessed artifact changed, appeared, or disappeared, THE cache SHALL invalidate only that artifact and keep the record and unrelated cached artifacts. A directory mtime change alone SHALL NOT invalidate the record. An unset timestamp alone SHALL NOT be treated as a change. The TTL SHALL also expire cached records even when modification times appear unchanged.
8. Cache management SHALL document explicit invalidation after caller writes and the automatic lookup freshness and TTL behaviour for external changes. Do not assume cross-process notifications or a filesystem watcher.

### 3. Derive the next action from the record and relevant artifacts

**User story:** As a developer, I want a change record to provide its next logical step so that listing and other consumers use one consistent interpretation.

1. THE `SpecRecord` interface SHALL provide a next-action operation that uses recorded lifecycle status, kind, selection context, and relevant lazily loaded artifacts.
2. WHEN a normal change is `building` and an existing readable task plan contains no unfinished tasks, THE next action SHALL be `verify`; WHEN the plan contains unfinished tasks, it SHALL be `build`.
3. WHEN the relevant task plan is missing, unreadable, malformed, or empty, THE record SHALL distinguish that condition and SHALL NOT treat it as a completed plan. The next-action operation continues to return the action string without an additional reason.
4. WHEN estimating or preparation artifacts affect the applicable next action, THE operation SHALL obtain only the artifacts needed for that decision and follow the lifecycle policy in force when the change is implemented.
5. THE next-action operation SHALL preserve the owning workflow for spikes, bugfixes, and refactors and the distinction between selected and unselected normal changes.
6. THE operation SHALL NOT infer `verified`, `approved`, or `complete` lifecycle status from task checkboxes and SHALL NOT mutate change state.
7. THE existing change-listing and runtime lifecycle consumers SHALL use the common record and next-action interface where applicable, without changing their output formats merely as a consequence of this refactor.
8. THE design SHALL use the existing lifecycle graph and skill metadata where they can express the applicable decision, and SHALL identify and address gaps for kind, selection, and artifact-dependent actions rather than maintaining a separate competing lifecycle map.

## Verification direction

Exercise fully lazy status and artifact loading, TTL expiry, directory and accessed-file modification detection including creation and deletion, cache reuse, missing/unreadable/malformed/empty artifacts, isolation, LRU eviction, explicit invalidation and held-record behaviour, and lifecycle next actions. Verify existing discovery, diagnostics, and CLI output remain compatible, aside from the requested next-action correction. Run the project's documented quality gates.

## Review-driven architecture and behaviour

1. `SpecRecord` SHALL own spec discovery through a class or static method, status parsing and spec-related operations, including a centrally resolved root accessible to consumers. The root abstraction SHALL avoid assuming that a future external Specle root is the worktree root.
2. Status access SHALL be an asynchronous, lazy record method that handles read and parse errors internally; records start unloaded. Artifact outcomes SHALL use a string enum.
3. A `Lifecycle` class SHALL encapsulate the lifecycle graph behind an API that does not require callers to know its representation. It SHALL resolve next actions for valid reachable states, kind, selection and relevant artifacts.
4. Listing and status SHALL respect valid installed lifecycle customisations without requiring unrelated inventory validation; packaged lifecycle declarations provide defaults when installed declarations are unavailable. Reload failures SHALL follow each command’s established error handling.
5. An unknown or unset file modification time SHALL NOT by itself invalidate a record. Failed artifact reads SHALL remain uncached and be retried on access.

For a selected normal change in `planned`, THE next action SHALL be `build` after required preparation is present, even when task boxes are checked. Build SHALL reconcile the plan and lifecycle state before handing off to verify.

## PR review: lifecycle and path ownership

1. THE `Lifecycle` class SHALL build and use an authoritative routing graph from managed skill lifecycle declarations, retaining source and target states, kind constraints, owning skills and next skills. It SHALL NOT rely on a competing hard-coded action map.
2. THE graph SHALL account for recorded lifecycle state, kind, selection from the current-change and current-sidecars registries, and relevant task and preparation artifacts. Extend declarations as needed to express those decisions.
3. Lifecycle action values SHALL use the managed-skill string enum throughout, with declarations converted at the input boundary.
4. THE system SHALL remove lifecycle scope from metadata and graph representation; do not add it to `SpecRecord`.
5. THE spec interface SHALL restrict artifact access to spec artifacts, centralise artifact names and provide one reusable authority for Specle paths, including specs, archive and selectors, established from the Specle root.
6. WHEN installed skill declarations cannot be enumerated, THE lifecycle SHALL use packaged declarations. Reporting SHALL NOT validate installed lifecycle graphs or silently replace valid customisations based on graph diagnostics.
7. Verify selective artifact refresh after creation, replacement, change or deletion and retention of unrelated cached artifacts.

An active planned bugfix or refactor SHALL report `build` regardless of task checkbox completion; build reconciles the plan and hands off to verify.

The process-local cache SHALL coordinate overlapping async tasks so lookups, insertion, eviction, invalidation and clearing cannot leave an untracked live record. Each record SHALL coordinate artifact state and in-flight reads with refresh and whole-record invalidation, without deadlocks or nested acquisition of a non-reentrant lock.

For a normal change recorded as `planned`, THE lifecycle SHALL derive the effective stage for next-action evaluation from required preparation artifacts. If an estimate, required design or task plan is missing or invalid, it SHALL route to the first needed step before build. A change already recorded as `building` SHALL NOT be routed back through preparation. An S-sized change does not require design; bugfix and refactor sidecars do not require estimate or design. This evaluation SHALL NOT alter the recorded status.

Lifecycle SHALL obtain selection context itself from the current-change and current-sidecars registries; callers pass the spec record without separately passing registry contents.

When a planning skill repairs a missing or invalid prerequisite for a selected `planned` change, it SHALL preserve the recorded `planned` status. Graph routes SHALL recommend only skills that can operate on the recorded state.
