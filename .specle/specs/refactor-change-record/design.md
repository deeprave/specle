# Design: Refactor change record

## Overview

Provide one async record interface for discovery, lazy artifact reads and next actions, backed by a bounded process-local cache. Preserve the existing discovery and reporting contracts.

## Architecture

`SpecRecord` owns discovery of valid active and archived names through a class or static method and obtains instances from the shared cache; project-wide snapshot consumers use that interface. A newly obtained record has no file content; discovery loads and validates status only when constructing its validated snapshot. Consumers use the same records for artifacts and next actions. Listing and status reporting delegate to the record instead of re-reading artifacts or maintaining separate action maps. Lifecycle validation continues to use managed skill metadata and the inventory graph.

## Records and cache

Cache keys contain the resolved project root, location (active or archive), spec name and any status-validation mode that changes the result. Use an internal limit of 128 records and a 60-second TTL, with least-recently-used eviction; neither is a user-facing setting. Record lookup returns a fully lazy object without reading status or other file contents. Discovery triggers status loading and validation as required by its existing diagnostics.

On every cache lookup, compare the spec directory's modification time and the recorded modification times of every file previously accessed through the record, including files previously missing. A directory mtime alone does not detect edits to existing file contents, so each accessed file must be checked. An observed change, creation or deletion invalidates the entry and returns a new fully lazy record; an unset or unknown timestamp alone does not establish a change. TTL expiry also replaces it even when timestamps match. Use filesystem metadata with the highest available timestamp precision; TTL bounds reuse where metadata fails to reflect a change. No files are read just to check freshness.

Represent artifact outcomes explicitly as available content, missing, empty, or an actionable read/parse failure. Cache only successfully read, nonempty and valid artifacts. Missing, empty, malformed and unreadable results are returned to the caller but not cached, so the next access retries them. Record the file mtime after reading without a pre-read mtime check. Keep spec, requirements and design as text; parse task boxes and estimate size only when their interpretation is needed. Preserve the existing unordered-checkbox task format. Distinguish malformed task plans from completed plans, including malformed checkboxes or unclosed code fences.

Provide record lookup, targeted invalidation and full cache clearing. Invalidation, freshness replacement, TTL expiry or eviction marks held records stale; subsequent artifact or next-action access on such a handle fails clearly and requires reacquisition. Discovery snapshots may exceed the cache capacity, so listing and other snapshot consumers reacquire records before accessing their status or artifacts. Make named record resolution async and reacquire from the cache: an evicted record is replaced with a fresh record containing no file content, which loads on demand. Callers explicitly invalidate after their own writes, deletions or moves. External edits are detected at the next cache lookup through the timestamp checks or TTL; a held handle does not independently observe an edit before a lookup or explicit invalidation. No watcher or cross-process notification is assumed.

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

For a selected normal change in `planned`, interpret its task plan before choosing `build`; choose `verify` only when the plan is valid and all tasks are complete. Preserve existing preparation and invalid-artifact handling.
