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

- [x] 13. Align selected planned changes’ next action with build preflight by returning `verify` for a valid completed task plan.
