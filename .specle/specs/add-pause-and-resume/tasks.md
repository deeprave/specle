# Tasks: Add pause and resume for changed active work

- [x] 1. Add marker-based suspension and first-build evidence.
  - [x] 1.1 Add failing schema, lifecycle and reporting tests for `first_build_at`, `.paused.json` normal suspension, unchanged member status and clean no-stash pause.
  - [x] 1.2 Implement marker schemas, record discovery and lifecycle routes while preserving spike `status: paused` behaviour.
- [x] 2. Implement primary-worktree pause preparation.
  - [x] 2.1 Add disposable-Git tests for primary-worktree scope, temporary-marker publication, exact refs and unrelated-work obstruction.
  - [x] 2.2 Add installed/blueprint `pause-spec`, ignore/path support and selector/registry suspension without status mutation, reset or force operations.
- [x] 3. Suspend and restore associated sidecar groups.
  - [x] 3.1 Add tests for reciprocal started-sidecar selection, parent/member markers and unbuilt-sidecar release.
  - [x] 3.2 Update Build and lifecycle helpers to preserve `first_build_at` and pause only the eligible group.
- [x] 4. Route activation through group resume.
  - [x] 4.1 Add tests for marker-first activation, no-stash recovery, complete-group validation and selector/registry restoration.
  - [x] 4.2 Update activation routes to restore exact optional refs and unchanged lifecycle status before ordinary continuation.
- [x] 5. Rebase against current targets and preserve recovery choices.
  - [x] 5.1 Add tests for refreshed `origin/main`, local-target rebases, default contexts and rebase/ref conflicts.
  - [x] 5.2 Implement explicit resolve, abort or user-directed restart guidance with no automatic reset or substitution.
- [x] 6. Align suspended reporting and lifecycle owners.
  - [x] 6.1 Add tests for suspended normal versus paused spike display and explicit blocked/routed operations.
  - [x] 6.2 Update reporting plus affected lifecycle skills to diagnose marker state without discarding it or inventing locks.
- [x] 7. Refresh capability and workflow documentation.
  - [x] 7.1 Update capability proposal for marker suspension, sidecar groups and reporting.
  - [x] 7.2 Align guidance with primary-worktree scope and `add-spec-locking` deferral.
- [x] 8. Verify integrated behaviour with focused disposable-Git tests and `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, and `uv run ty`.
- [x] 9. Address accepted post-review suspension corrections.
  - [x] 9.1 Require complete marker recovery evidence, including nullable `stash_ref`, and add negative validation coverage.
  - [x] 9.2 Validate grouped started-sidecar eligibility while releasing unbuilt locally active sidecars.
  - [x] 9.3 Audit applicable skills and CLI surfaces for marker-backed suspension recognition and add focused coverage.
- [x] 10. Address accepted correction-review findings.
  - [x] 10.1 Reject grouped markers whose shared recovery evidence, including `stash_ref`, differs across members.
  - [x] 10.2 Make all applicable `specle` CLI reports distinguish semantically invalid pause markers from valid suspension.
- [x] 11. Render pause-marker semantics in `spec <name> --status`.
- [x] 12. Centralise complete pause-group reporting validation across `spec --status`, `specs`, and `status` without duplicating command-specific logic.
- [x] 13. Make registry membership, rather than relationship metadata, govern active sidecar pause and recovery.
  - [x] 13.1 Add positive coverage that a started sidecar group is valid without a relationship and that guidance derives membership from `current-sidecars` before the registry is cleared.
  - [x] 13.2 Update lifecycle helpers, pause/resume skills, activation, Build, and blueprint guidance so a sidecar relationship is created at its first Build and remains historical delivery-linking metadata only.
- [x] 14. Support parent-owned pause refs and explicit sidecar detachment.
  - [x] 14.1 Add positive coverage for parent-only protected-ref ownership and complete semantic member validation.
  - [x] 14.2 Update lifecycle helpers and abbreviated workflow guidance so first Build is the only relationship-creation point, while sidecar activation detaches its marker and link from a paused parent group.
- [x] 15. Replace peer pause groups with parent-owned sidecar membership and validate protected refs.
  - [x] 15.1 Make parent markers own sidecar membership and let each sidecar record only its parent; cover detachment with remaining sidecars.
  - [x] 15.2 Clarify independent-sidecar ref ownership and reject empty non-null protected refs in schema and runtime validation.
- [x] 16. Replace peer-membership marker fields with directional `change` and `sidecars` fields across schema, validation, reporting, skills and blueprints; remove self-parent and independently paused sidecar assumptions.
- [x] 17. Enforce at most one registered sidecar without an active change across registration and diagnostics, while allowing a change to be activated with that sidecar present without creating an association. Verify the supported scenarios without adding negative regression tests.

- [x] 18. Preserve each associated sidecar's own saved status and fresh starting spec in its paused marker; make it discoverable and independently restartable without the change ref.
- [x] 19. Record detached sidecars in the change marker and guide recovery to preserve their separately developed work, including ignored markers and overlaps without textual conflicts.

- [x] 20. Discover and report clean paused changes from their authoritative marker and recorded branch or head, even when default-branch status is missing or different.
- [x] 21. Restore any recorded lifecycle status without an activation-status allowlist and route to the existing next action.
- [x] 22. Diagnose a missing recorded protected ref as unrecoverable, prominently warn that saved work is lost, and provide the fresh-spec restart route.

- [x] 23. Allow a paused sidecar to be reported and restarted using its own and its change’s pause records even if the change’s protected ref is unavailable.

- [x] 24. Allow every recorded lifecycle status for an active, unarchived change to pause and resume; preserve archive as the boundary and do not replace a selected active change based on status.

- [x] 25. Preserve the active, unarchived status rule through validation after recovery.

- [x] 26. Implement cancellation cleanup for active and paused changes, including pause-like work inspection, user resolution of ambiguous work, ref and branch removal, relationship cleanup, and archival after cleanup.
- [x] 27. Preserve sidecar specs and plans, reset affected sidecars to defined with lifecycle fields cleared, unlink them, and remove cancellation recovery data after cleanup.

- [x] 28. Make interrupted cancellation retryable through cleanup and archival: write cancelled status before removing the final temporary recovery record, then archive after cleanup.
