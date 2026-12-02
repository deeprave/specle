# Tasks

- [x] 1. Define the managed `syncspecs` skill interface and register it in the managed-skill inventory, preserving the existing local selection and sidecar rules.
- [x] 2. Implement and exercise read-only inventory and named-spec preview, idle and branch preflight, and safe handling of staged, unstaged and untracked inventory changes.
- [x] 3. Implement scoped inventory commit and local/direct/branch delivery instructions, with unique branch naming and preservation of unrelated work during Git transitions.
- [x] 4. Implement policy-selected, backend-neutral change-request creation, tracking in `.specle/sync.json`, checking, finalization and failure reporting.
- [x] 5. Replace the spike activation preview handoff and reconcile installed and blueprint skills, delivery guidance, documentation and command references.
- [x] 6. Remove the `specle sync` CLI and exclusive host-specific code; preserve genuinely shared functionality and maintain outcome-focused coverage.
- [x] 7. Exercise the workflow in disposable Git repositories and controlled delivery scenarios, including all-or-nothing scope, pending request handling and activation integration.
- [x] 8. Run the required project quality gates and Specle validation, and check the implementation against the requirements.
- [x] 9. Handle a merge or synchronization blocked by unrelated work with stash and restore only after blockage; exercise successful and conflicting restoration.
- [x] 10. Record a created change request before requesting auto-merge and retain its record if the auto-merge request fails.
- [x] 11. Check for a selected spec before sidecar registry cleanup during delivery and check, and exercise the blocked case.
