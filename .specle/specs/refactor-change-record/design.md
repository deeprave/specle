# Design: Refactor change record

## Overview

Provide one async record interface for discovery, lazy artifact reads and next actions, backed by a bounded process-local cache. Preserve the existing discovery and reporting contracts.

## Architecture

`SpecRecord` owns discovery of valid active and archived names through a class or static method and obtains instances from the shared cache; project-wide snapshot consumers use that interface. A newly obtained record has no file content; discovery loads and validates status only when constructing its validated snapshot. Consumers use the same records for artifacts and next actions. Listing and status reporting delegate to the record instead of re-reading artifacts or maintaining separate action maps. Lifecycle validation continues to use managed skill metadata and the inventory graph.

## Records and cache

Cache keys contain the resolved project root, location (active or archive), spec name and any status-validation mode that changes the result. Use an internal limit of 128 records and a 60-second TTL, with least-recently-used eviction; neither is a user-facing setting. Record lookup returns a fully lazy object without reading status or other file contents. Discovery triggers status loading and validation as required by its existing diagnostics.

On cache lookup, compare the recorded modification times of accessed artifacts, including files previously missing. An observed change, creation or deletion invalidates only the affected artifact and its parsed state; unrelated cached content and the record remain. A directory mtime change is a signal to check artifacts, not a reason to discard the record. Removal or movement of the spec directory can invalidate the record. An unset or unknown timestamp alone does not establish a change. TTL expiry still replaces the record. Use filesystem metadata with the highest available timestamp precision; no files are read just to check freshness.

Represent artifact outcomes explicitly as available content, missing, empty, or an actionable read/parse failure. Cache only successfully read, nonempty and valid artifacts. Missing, empty, malformed and unreadable results are returned to the caller but not cached, so the next access retries them. Record the file mtime after reading without a pre-read mtime check. Keep spec, requirements and design as text; parse task boxes and estimate size only when their interpretation is needed. Preserve the existing unordered-checkbox task format. Distinguish malformed task plans from completed plans, including malformed checkboxes or unclosed code fences.

Provide record lookup, targeted invalidation and full cache clearing. Whole-record invalidation, removal or movement, TTL expiry or eviction marks held records stale; subsequent artifact or next-action access on such a handle fails clearly and requires reacquisition. Discovery snapshots may exceed the cache capacity, so listing and other snapshot consumers reacquire records before accessing their status or artifacts. Make named record resolution async and reacquire from the cache: an evicted record is replaced with a fresh record containing no file content, which loads on demand. Callers explicitly invalidate after their own writes, deletions or moves. External edits are detected at the next cache lookup through the timestamp checks or TTL; a held handle does not independently observe an edit before a lookup or explicit invalidation. No watcher or cross-process notification is assumed.

## Lifecycle resolution

Use installed managed skill lifecycle declarations as the authority for status, kind and next-workflow relationships; extend the graph representation where necessary to retain those constraints rather than duplicating a status-to-action table. Resolve selection and artifact-dependent decisions at the record boundary: selected normal work uses its preparation artifacts and estimate, unselected normal work activates, and sidecars and spikes retain their owning workflows. A readable nonempty valid task plan with all tasks checked leads a building normal change to verify; incomplete or missing, empty, malformed or unreadable plans cannot imply completion and must be distinguishable to consumers. Do not mutate status from task boxes.

## Errors and compatibility

Preserve valid-name and duplicate detection, active/archive selection, current diagnostics and text/CSV/JSON formats. Artifact failures remain visible to calling code without treating them as empty or missing. Do not introduce schema or API version bumps.

## Verification

Use outcome-focused tests for lazy loading, errors, cache reuse and eviction, stale handles, invalidation, project/location isolation and lifecycle decisions; exercise existing CLI reports and validation. Run the project quality gates.

## Review revisions

`SpecRecord` owns spec-specific operations including status parsing, discovery, root access and cache reacquisition. Keep one root-resolution authority instead of deriving roots by walking parent directories; its interface must accommodate a later external Specle root. Status is accessed through an async lazy method that handles errors internally. Use a string enum for artifact outcomes. Preserve the established diagnostics for failures when evicted records are reloaded.

A `Lifecycle` class encapsulates lifecycle graph representation and provides operations for next actions and other graph queries without exposing graph details to callers. Its valid-state decisions incorporate kind, selection and relevant artifacts. Use valid installed lifecycle declarations while avoiding full unrelated inventory validation during reporting, with packaged declarations as defaults when installed declarations are unavailable. Do not add diagnostics to status display.

Use behaviour-focused tests through public interfaces and temporary spec files. Apply pytest-maintenance to affected tests, consolidate repeated setup where useful, and isolate shared cache state. Set distinct modification times explicitly in timestamp tests.

For a selected normal change in `planned`, route to the first needed preparation step or to `build`. Checked task boxes do not bypass the build lifecycle.

## PR review revisions

`Lifecycle` constructs an authoritative routing graph from managed skill lifecycle declarations, retaining source and target states, kind constraints, owner and next action. Express the context required to determine routing in declarations and graph queries rather than scattered action shortcuts. Feed it the current-change selection and current-sidecars registry together with the relevant record and lazily read artifacts. Managed-skill `StrEnum` members represent actions; convert declarations at the boundary. Remove the unused scope selector and update its documentation and affected tests.

Provide a spec-specific artifact interface and central names and paths for the Specle root, spec and archive directories, selectors and artifact files. Derive paths through a shared interface instead of repeated literal path construction, keeping a future external Specle root possible. Use packaged declarations when installed skills cannot be enumerated; do not perform graph validation as part of display commands. Preserve the prior decisions about concurrency, post-read timestamps and deterministic test-only timestamp writes.

Exercise selective refresh after a missing artifact is created and successful artifact reuse before a cache lookup. Continue to use behaviour-focused tests and the project’s quality gates.

The graph routes a selected planned sidecar to `build` for both bugfix and refactor kinds, regardless of task checkbox completion.

## Async cache coordination

Coordinate the cache mapping and each record’s artifact state using async gates. Keep cache-level critical sections short where practical, avoid nested acquisition and lock-order deadlocks, and ensure concurrent reads, refreshes and whole-record invalidation cannot corrupt bookkeeping or return invalidated data. Concurrent tasks must not receive different live records for the same cache entry. Exercise overlapping lookup, artifact reads, selective refresh and invalidation without cross-process locking.

## Effective stage and selection

For next-action evaluation of a planned normal change, `Lifecycle` derives an effective stage using the required estimate, design where applicable, and task plan. A missing or invalid prerequisite directs routing to the earliest needed preparation skill before build. A building record is not routed back through preparation. This is a read-only interpretation and does not mutate `status.json`. S-sized changes skip design; bugfix and refactor sidecars follow their abbreviated prerequisites.

`Lifecycle` owns reading selection context from current-change and current-sidecars using the project path interface. Its callers supply the record, not separately extracted selection names. Keep this context fresh enough for the invoking report and preserve the graph as the authority for choosing actions.

Planning skills accept a selected change recorded as planned when their corresponding required artifact is missing or invalid, preserve its planned status during that repair, and retain existing work. Build accepts planned records with completed task plans, establishes the building lifecycle stage and hands off to verify. Display evaluation itself remains read-only.
