# Tasks

- [x] 1. Introduce per-document skill and policy version metadata, initialize blueprints from the existing project version, and retain lifecycle and index behavior.
- [x] 2. Replace managed skill and policy update planning with version comparisons, preserving unmanaged collision confirmation, dry-run, force and all-or-nothing preflight.
- [x] 3. Replace checksum-based managed inventory validation with shared version-based comparison, including missing and unexpected entries and missing versions; align verify guidance.
- [x] 4. Remove obsolete manifest and managed-content fingerprint support while retaining unrelated uses of hashes and manifests; update CLI reporting.
- [x] 5. Update the release skill to compare each versioned blueprint document against the previous release tag and stamp only changed documents, or all documents when there is no prior release.
- [x] 6. Reconcile documentation and focused behavior tests for installation, update, validation, release and the generated skill index.
- [x] 7. Run the required project quality gates and Specle validation, and reconcile the results against the requirements.
- [x] 8. Treat newer installed skill and policy versions as preflight conflicts that only `--force` may override; cover mixed update plans and explicit downgrade.
- [x] 9. Treat malformed managed policy versions as missing consistently in update and validation, with behavioral coverage.
- [x] 10. Exercise release version selection in a temporary Git repository for changed, unchanged and new documents, including no previous release.
- [x] 11. Reject missing or invalid packaged blueprint versions during validation and update preflight, while treating malformed installed policy versions as unversioned.
- [x] 12. Reject mismatched and unclosed policy version quotes in packaged preflight and treat them as unversioned for installed policies; cover both outcomes.
- [x] 13. Consolidate skill and policy ownership under `specle_managed: true`, retaining skill grouping and managed/unmanaged update behavior.
- [x] 14. Remove stale-index rejection from update preflight and regenerate the generated index after approved updates; retain metadata/lifecycle validation and read-only dry runs.
- [x] 15. Validate dependencies and lifecycle against the projected update inventory; verify real managed dependency collisions are reported before writes and can be approved.
- [x] 16. Validate the actual force replacement inventory before writes; cover repair of retained matching-version skills with invalid dependencies or lifecycle.
- [x] 17. Make force dry-run report actual managed replacements and retirements, including matching versions, and verify preview remains read-only.
