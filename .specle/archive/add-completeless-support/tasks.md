# Tasks: stage capability changes until delivery

- [x] 1. Define the managed `capability-merge` workflow and its addendum, ownership, locking, recovery and conflict rules; install matching blueprint and local copies.
- [x] 2. Update staging guidance at implementation and delivery boundaries so pending sections describe actual work, are idempotently refreshed and preserve confirmed and other pending content.
- [x] 3. Update completion and sync guidance to reconcile after direct delivery or a merge to the default branch, preserving pending content after intermediate or unmerged outcomes.
- [x] 4. Update cancellation guidance to remove only the cancelled change's pending sections while retaining confirmed and unrelated pending capabilities.
- [x] 5. Update capability-reading guidance and user-facing documentation to distinguish confirmed and pending content, including backward-compatible existing documents.
- [x] 6. Verify supported staging, revision, conflict, delivery, cancellation and retry scenarios; run applicable project quality gates and Specle validation.
- [x] 7. Preserve affected pending capability files across checkout changes with collision, index and recovery safeguards.
- [x] 8. Remove pending capability sections of sidecars reset by parent cancellation without affecting separately developed sidecars.
- [x] 9. Clean pending sections before removing the records that identify sidecars reset by cancellation.
- [x] 10. Preserve cleaned capability files across cancellation branch switches without restoring removed sections.
- [x] 11. Retain sidecar identifiers until cancellation checkout preservation succeeds.
- [x] 12. Remove stale pending capability sections before detaching and freshly restarting a paused sidecar.
- [x] 13. Reconcile only delivered capability effects and retain undelivered effects in the pending section.
- [x] 14. Reconcile evidenced earlier deliveries while preserving active follow-up and undelivered capability effects.
