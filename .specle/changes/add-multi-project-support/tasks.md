# Tasks: Multi-project support

Each implementation task starts with a failing behavioural test, then implements the smallest passing slice and runs its focused tests. Preserve unrelated work.

- [x] 1. Establish durable project registrations (`src/specle/project_registry.py`, `tests/test_project_registry.py`).
  - [x] 1.1 Test independent membership without sessions, validated names and separate checkout locations, idempotent writes, conflicts and concurrent updates.
  - [x] 1.2 Implement bounded locking, validation, atomic registry updates and safe retries; retain existing projects and avoid a second identifier.
- [x] 2. Resolve project context and checkout associations (`src/specle/paths.py`, `src/specle/main.py`, project registry and tests).
  - [x] 2.1 Test registered primary and linked worktrees, unrelated same-name repositories, ambiguity and unavailable checkouts.
  - [x] 2.2 Implement discoverable project names and session-independent worktree resolution with actionable errors.
- [x] 3. Integrate final shared connection (`src/specle/shared_control.py`, `src/specle/main.py`, `tests/test_shared_initialisation.py`, `tests/test_migration_records.py`).
  - [x] 3.1 Test connection without sessions, name conflicts before transfer, late registration, partial connection failure and retry.
  - [x] 3.2 Implement conflict preflight and retryable final registration without publishing membership before migration succeeds.
- [x] 4. Integrate session registration (`src/specle/session_registry.py`, `tests/test_shared_sessions.py`).
  - [x] 4.1 Test rejection of an unregistered shared project, preservation of independent memberships, final-session removal, write failure and concurrent registry/session updates.
  - [x] 4.2 Require existing shared membership, maintain consistent lock ordering and report session write failures.
- [x] 5. Resolve legacy ownership (`src/specle/paths.py`, `src/specle/change_record.py`, project registry and tests).
  - [x] 5.1 Test project-owned legacy records, shared records with missing, invalid or unregistered owners, and unsupported ambiguous registration.
  - [x] 5.2 Implement context-aware ownership resolution without assigning shared unknowns to the caller or losing old data.
- [x] 6. Filter inventory (`src/specle/main.py`, `src/specle/status_report.py`, `tests/test_main.py`, `tests/test_status_options.py`).
  - [x] 6.1 Test current, named, multiple, all, empty and unknown projects for active and archive inventories, including text, Markdown, JSON and CSV and foreign dependency context.
  - [x] 6.2 Implement argument handling, scoped selection, owner rendering and diagnostics while preserving existing single-project outputs where possible.
- [x] 7. Apply project-aware listing guidance (`src/specle/blueprints/skills/list/SKILL.md`, managed inventory tests and CLI documentation).
  - [x] 7.1 Test skill and CLI agreement on filters, selectors and displayed relationship context.
  - [x] 7.2 Update managed list guidance and relevant user documentation.
- [x] 8. Enforce ownership before mutations (`src/specle/blueprints/workflows/`, lifecycle skills, CLI mutation entry points and tests).
  - [x] 8.1 Test foreign, unresolved and unreadable owners for target changes, local selectors and affected sidecars, including paused and recovery paths where applicable.
  - [x] 8.2 Implement reusable ownership preflight and invoke it before lifecycle, selector, worktree, delivery or external mutations, retaining reservations and existing safeguards.
- [x] 9. Support cross-project definitions (`src/specle/blueprints/skills/define/SKILL.md`, applicable workflows and tests).
  - [x] 9.1 Test explicit registered target with no session, target guidance availability, preserved caller state and global active/archive collisions.
  - [x] 9.2 Implement target-context guidance and unselected creation without mutating the target checkout.
- [x] 10. Discover registered projects for shared rename (`src/specle/rename.py`, `src/specle/reconcile.py`, `tests/test_rename.py`, `tests/test_reconcile.py`).
  - [x] 10.1 Test real Git repositories and linked worktrees across registered projects, both selectors, reconciliation rename, inaccessible participants and unchanged selectors.
  - [x] 10.2 Implement registry snapshot, complete worktree discovery and fail-closed preflight, with appropriate revalidation before rename.
- [x] 11. Document and validate supported upgrades (`SPECLE-CLI.md`, managed guidance, migration and integration tests).
  - [x] 11.1 Test existing local and shared installations, legacy reconciliation, retry behaviour and preserved project-owned guidance.
  - [x] 11.2 Document project discovery, registration, filtering and ownership errors; ensure managed installed guidance matches the blueprint.
- [x] 12. Run integrated verification (`tests/` and project quality tooling).
  - [x] 12.1 Exercise end-to-end connection, session registration, listing, ownership, definition and rename scenarios across multiple projects.
  - [x] 12.2 Run the required pytest, Ruff check and format, ty, managed blueprint and installed guidance checks; record evidence for verification.

- [x] 13. Reject cross-project session registration (`src/specle/session_registry.py`, `tests/test_shared_sessions.py`).
  - [x] 13.1 Reproduce explicit and inferred foreign project registration from the caller’s worktree, and cover valid same-project and new-project registration.
  - [x] 13.2 Resolve the caller’s project and reject a mismatch before any shared registry mutation; run focused tests.
- [x] 14. Refuse uninspectable shared selectors (`src/specle/rename.py`, `tests/test_rename.py`).
  - [x] 14.1 Reproduce dangling selectors for ordinary and reconciliation rename and preserve the selector and change records.
  - [x] 14.2 Fail closed for selectors that exist but cannot be inspected, while continuing to inspect every registered worktree; run focused tests.

- [x] 15. Remove the public project registration command; only init or migrate with shared control registers projects, and session registration requires existing shared membership.

- [x] 16. Restore existing automatic archive-name repair after reconciliation, including shared mode.

- [x] 17. Validate session removal against the current Git repository and preserve Git-first close behavior, including failure paths.
- [x] 18. Move shared rename and reconciliation discovery to unlocked preflight; perform the target rename and subsequent reference updates under separate, narrowly scoped locks.

- [x] 19. Remove the unrequested project subcommands, session close flag, nested registration locks, shared-repair restriction and added pending-rename recovery handling. Retain agreed project scoping and provide `specle projects` for discovery.

- [x] 20. Coordinate destination-name claims across active and archive operations; preserve separate collection locking.
- [x] 21. Lock each affected change separately when updating rename references.
- [x] 22. Report Git checkout discovery errors without guessing project identity.
- [x] 23. Keep session-association rename handling simple and prevent unreadable filename/content mismatches.
- [x] 24. Resolve session worktree paths for comparison while retaining revision validation.
- [x] 25. Strengthen existing multi-project CSV coverage to check both rows and project values.
