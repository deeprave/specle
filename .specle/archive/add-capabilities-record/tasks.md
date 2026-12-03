# Tasks

- [x] 1. Remove the superseded capability status schema and test changes; retain the existing schema version.
- [x] 2. Update the lifecycle and normal and sidecar preparation flows to invoke `distil` after planning reaches `planned`, for normal and sidecar work, before build. Generate a per-spec `capabilities.md` proposal or omit it when no capabilities are affected.
- [x] 3. Refresh the proposal when `revise` changes its source documents; allow no-impact sidecars to omit it.
- [x] 4. Make `complete` compare and apply the final proposal to the roster before archive as a recoverable operation that restores prior files on failure, preserving existing edits that would otherwise be overwritten or deleted, and presenting a recommended resolution; cancellation must not apply proposals.
- [x] 5. Extend `syncspecs` to deliver capability records with spec and archive inventory.
- [x] 6. Reconstruct this project's current capability records from completed archives in chronological order, excluding cancellations, using requirement and WHEN/THEN scenario structure.
- [x] 7. Synchronize the installed lifecycle policy with its blueprint, then verify the guidance and project quality gates.
- [x] 8. Add `distilled` to the lifecycle enum, schema, graph and skill contracts without a version bump; verify no-impact and affected work both advance.
- [x] 9. Make explicit distillation of defined work complete applicable planning to `planned`, and ensure directly invoked sidecar build distils first without replacing the current selection.
- [x] 10. Exercise interruption during capability application and archival, restoration and retry without inventing capability state in status.
- [x] 11. Reuse completed preparation for any spec unless its spec or design has changed; ensure activation of a distilled sidecar does not invoke an ineligible preparation workflow.
- [x] 12. Extend abbreviated preparation-only hand-offs to `distil`, returning without build, and exercise a defined sidecar with no capability impact advancing to `distilled`.
- [x] 13. Include all active status records affected by dependency and reciprocal-link cleanup in completion recovery preimages and restoration.
- [x] 14. Clarify proposal comparison against the current capability, preserving unaffected content and seeking user direction when interactions are ambiguous, without baseline tracking.
- [x] 15. Add `distilled` to the supported statuses in the frontmatter reference and verify the updated guidance.
