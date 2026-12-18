# Tasks: Shared Specle control plane

- [x] 1. Establish shared and local path resolution in `src/specle/paths.py` and callers.
  - [x] 1.1 Add focused tests for standalone projects, worktree bindings and inherited root bindings, relative and absolute paths, arbitrary names and symlinks.
  - [x] 1.2 Implement the resolved control directory and separate worktree-local selectors; migrate relevant CLI path consumers.
- [x] 2. Route shared spec, archive and capability operations and locks to the control directory.
  - [x] 2.1 Add tests for authoritative record and lock sharing across linked worktrees and isolation of local selectors.
  - [x] 2.2 Update `src/specle/spec_locks.py`, `src/specle/collection_locks.py`, lifecycle and inventory callers to use resolved paths and existing lock ordering.
- [x] 3. Coordinate shared context updates.
  - [x] 3.1 Add focused tests for `specle lock --context`, lock ordering and locked reread/update across worktrees.
  - [x] 3.2 Extend the lock CLI and holder, and update `src/specle/blueprints/policies/context.md` and locking guidance for shared context.
- [x] 4. Store the session registry in per-spec files.
  - [x] 4.1 Add tests for per-spec records, spec and worktree uniqueness, registration, listing and removal.
  - [x] 4.2 Update `src/specle/session_registry.py`, session CLI and ignored control-directory setup while preserving association data and commands.
- [x] 5. Register active sessions and coordinate reservations.
  - [x] 5.1 Add meaningful guidance or behaviour checks for main sessions, standalone sidecars, linked sidecars and the then-current association cleanup guidance.
  - [x] 5.2 Update activation and related skills so session associations and individual reservations follow the agreed ownership boundaries.
- [x] 6. Establish new-session binding and ownership.
  - [x] 6.1 Add checks for the originating reservation check, absolute worktree binding and new-session identity and reservation recheck.
  - [x] 6.2 Update `session` guidance and relevant integration to bind the new worktree before its own activation without handing over the originating session identity.
- [x] 7. Update completion and synchronisation workflows.
  - [x] 7.1 Add checks for full out-of-worktree completion and `syncspecs` archival and Git operations in the control-directory repository.
  - [x] 7.2 Update `complete`, `syncspecs`, their policies and CLI support to apply capabilities, archive and synchronise at the agreed boundaries.
- [x] 8. Audit lifecycle skills and managed distribution.
  - [x] 8.1 Check representative lifecycle flows from activation through completion with shared records and local selectors, including blueprint installation and update.
  - [x] 8.2 Update affected managed skills, policies, blueprints and documentation consistently, including local ignore rules and ignored shared session data.
- [x] 9. Verify the integrated change.
  - [x] 9.1 Run targeted tests and the configured `uv` invocations of pytest, ruff check, ruff format and ty.
  - [x] 9.2 Review requirements, capability proposal and delivery behaviour against actual evidence.

- [x] 10. Retain session associations until cleanup.
  - [x] 10.1 Check pause, completion and cancellation guidance retains associations and `session clean` remains responsible for removing unneeded associations.
  - [x] 10.2 Update the installed and packaged control-paths policy and lifecycle skills to preserve the association through those lifecycle operations.
  - [x] 10.3 Resolve how an unneeded main-worktree association is removed so another spec can register.

- [x] 11. Coordinate multi-record session traversal.
  - [x] 11.1 Test that session listing waits for the existing registry lock.
  - [x] 11.2 Acquire the existing session lock while listing records, preserving empty-registry behaviour.

- [x] 12. Reconcile terminal inventory and cancellation guidance.
  - [x] 12.1 Test terminal change and sidecar reporting, paused precedence, and concurrent sidecar dependency context.
  - [x] 12.2 Route unarchived terminal changes and sidecars to `syncspecs` and include them in CLI inventory.
  - [x] 12.3 Update the specs skill, lifecycle guidance and cancellation entrypoints in installed and packaged guidance.

- [x] 13. Honour the configured delivery model for the control checkout.
  - [x] 13.1 Check sync guidance for a separate control checkout and its delivery model.
  - [x] 13.2 Update installed and packaged sync guidance, including any starting-branch requirements and branch-and-PR delivery.

- [x] 14. Resolve control paths when Git metadata is separate.
  - [x] 14.1 Test a separate Git directory in the main checkout and an explicitly bound linked worktree.
  - [x] 14.2 Use the main checkout top-level path and preserve conventional linked-worktree inheritance; report when an explicit binding is required.
  - [x] 14.3 Update CLI path guidance and verify the resulting workflows.

- [x] 15. Route outstanding review follow-up to resolve before commit, including incomplete dispatch without pending replies.
- [x] 16. Read paused status safely when shared records are outside the worktree.
- [x] 17. Treat an empty control-directory binding like a missing binding.
- [x] 18. Report actual duplicate-spec locations in shared control directories.

- [x] 19. Recover paused status and inspect pause refs using the recorded worktree and appropriate control record evidence across separate repositories.
- [x] 20. Report unavailable explicit control directories, dangling binding symlinks and Git metadata errors while preserving supported defaults.
- [x] 21. Publish pause records through temporary files in their destination directories.
- [x] 22. Remove spike project-commit assumptions and route spec record delivery through syncspecs.
- [x] 23. Implement completion readiness using ignored `.completed.json` across lifecycle routing, complete and syncspecs; keep cancellation independent.
- [x] 24. Retain paused main-worktree session associations during cleanup.
- [x] 25. Coordinate control and worktree ignore-file updates by locking, rereading and writing each `.gitignore` in place.
- [x] 26. Run all required checks and reconcile accepted review follow-up.

- [x] 27. Clear the matching worktree-local selector after successful spike completion.
