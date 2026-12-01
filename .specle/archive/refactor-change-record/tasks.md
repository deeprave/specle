# Tasks

- [x] 1. Rename the shared record to `SpecRecord` and implement fully lazy status and artifact outcomes while preserving discovery validation and diagnostics.
- [x] 2. Add bounded internal LRU and TTL lookup, project/location isolation, directory and accessed-file freshness checks, invalidation, cache clearing and stale-handle behaviour.
- [x] 3. Move task-plan and estimate interpretation into the record interface, distinguishing missing, empty, malformed and unreadable artifacts.
- [x] 4. Extend lifecycle metadata resolution for kind, selection and artifact-dependent next actions without a competing lifecycle map.
- [x] 5. Integrate the record and action interface into discovery, listing, status and lifecycle consumers while preserving output contracts.
- [x] 6. Document cache ownership, invalidation and external-edit behaviour for internal consumers.
- [x] 7. Retry missing, empty, malformed and unreadable artifacts on subsequent access without caching their outcomes; retain post-read mtime tracking and the existing task format.
- [x] 8. Make named record resolution async and reacquire evicted records as fully lazy replacements.

- [x] 9. Move spec discovery, status parsing, root access and cache reacquisition behind the `SpecRecord` interface, with async lazy status access and internally handled errors.
- [x] 10. Encapsulate lifecycle graph construction and queries in `Lifecycle`; resolve next actions for valid states and preserve installed customisations and packaged fallback during reporting.
- [x] 11. Correct reload failure handling and timestamp freshness so unset mtimes alone do not invalidate records; represent artifact outcomes with a string enum.
- [x] 12. Align affected consumers and behaviour-focused tests with the revised interfaces, using deterministic modification times and isolated cache state.

- [x] 13. Route selected planned changes through build regardless of completed task boxes.

- [x] 14. Centralise Specle paths and artifact names and make artifact access specific to spec records.
- [x] 15. Remove the unused lifecycle scope selector from metadata, graph representation, documentation and affected tests.
- [x] 16. Build and use the authoritative lifecycle routing graph with managed-skill enum actions, declaration-driven context and both current-change and current-sidecars selection.
- [x] 17. Fall back to packaged lifecycle declarations when installed skills cannot be enumerated, preserving valid installed customisations.
- [x] 18. Cover observable artifact reuse and selective refresh after artifact creation, change, replacement and deletion.

- [x] 19. Route active planned sidecars through build regardless of completed task boxes.

- [x] 20. Coordinate cache mapping and record artifact state across async tasks without nested lock acquisition or stale in-flight reads.

- [x] 21. Preserve records and unaffected cached artifacts on artifact or directory mtime changes, refreshing only affected artifacts.

- [x] 22. Derive the effective stage for planned normal changes from required preparation artifacts before routing to build; preserve recorded status and do not recheck preparation for building work.
- [x] 23. Move current-change and current-sidecars selection lookup into `Lifecycle` and simplify record and reporting callers.

- [x] 24. Preserve planned status during prerequisite repair and align graph routes and build preflight so completed plans proceed through building before verify.

- [x] 25. Record actual task progress when reconciling an existing task plan in the skill and lifecycle policy.
