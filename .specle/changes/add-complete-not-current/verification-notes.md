# Verification notes

An isolated Git fixture reproduced the branch switch failing when completion modified a change record that existed only on the PR branch. A manual snapshot, checkout and restoration preserved the record on main; the reverse switch restored the same record, including an ignored-style reservation and a user-owned reference. This exercises Git behaviour manually, not an agent executing the skill. The managed workflow states the preservation, collision and failure rules; a broader agent-driven integration remains a separate verification concern.

The lifecycle test suite passed 169 tests after enabling the explicit completed-change triage edges. Blueprint and project validation passed.

A second isolated Git exercise reproduced an untracked completion record blocking fast-forward and preserved the snapshot across that update. Read-only GitHub inspection returned both open and merged PR states; the lifecycle graph accepts the completed-change triage transitions. These checks do not execute the agent triage skill against a PR.

A separate isolated Git fixture rebased an active feature branch after preserving the completed record; the other selection, sidecar registry and unrelated untracked work remained intact. Additional fixtures confirmed Git reports a main branch owned by another worktree and leaves a conflicting rebase and unrelated work available for recovery. These are manual Git exercises, not automatic executions of the skills.

The user approved lifecycle tests, isolated Git fixtures and manual guidance checks in place of automated agent execution for the PR and sync scenarios. Reviewed the unmerged and merged PR guard, pending finalisation discovery and no-op delivery instructions. Actual open and merged PR states were inspected read-only. An isolated local Git fixture exercised a direct local commit, local feature-branch merge and push to a local bare upstream; these do not execute the corresponding skills.

The full suite passed: 686 passed and 7 skipped. Ruff, format, ty, Vale, CSpell, Markdownlint, blueprint validation and project validation passed. The accepted verification approach uses lifecycle tests, disposable Git exercises and manual skill-guidance checks; it does not execute the instructional skills end to end.

An isolated linked worktree detached at the primary main commit, switched to a new branch without removing the earlier branch, and was removed from the primary checkout after inspection. A registry test verifies that revision-checked removal followed by registration associates the same worktree with the new change and branch. The fixture exercises Git operations directly; it does not execute the instructional skills.

After the session revision, the full suite passed with 686 tests and 7 skips; Ruff, formatting, ty, documentation checks and Specle validation passed. The linked-worktree reuse and closure exercises are manual Git and registry checks, not end-to-end agent skill execution, consistent with the agreed verification approach.

For the named unmerged correction, focused lifecycle, session and guidance checks passed (5 tests); Specle validation and documentation checks passed. The most recent full suite passed 686 tests with 7 skipped before this guidance-only correction. The PR-state hand-off is reviewed through the agreed manual guidance approach.

The latest full test run passed 687 tests with 7 skips; a separately executed schema test also covered the pending follow-up state. Ruff, format, ty, Vale, CSpell, Markdownlint, blueprint validation and project validation passed for the relevant source guidance. Manual checks of the installed and blueprint skills covered final closure, pause recovery, separate follow-up delivery and its case-specific target, intermediate PR merges, session selection safeguards and the Mermaid overview. Installed skills and policies match their blueprints. As agreed, these checks do not execute instructional skills end to end.

For the two latest guidance corrections, the completed-change lifecycle routing test passed; blueprint and project validation, Vale, CSpell and Markdownlint passed. Manual review confirmed the completed-origin transition and activation guard ordering for docs and release. Installed and blueprint skill copies match. The previous full suite passed 687 tests with 7 skips before these guidance-only corrections; skills were not executed end to end.

For the completed-origin scope correction, the focused lifecycle test passed; blueprint and project validation, Vale, CSpell and Markdownlint passed. Manual guidance checks confirmed scope persistence before the transition and lookup during resolution and retry. Installed and blueprint copies match. The previous full suite passed 687 tests with 7 skips before this guidance-only change; instructional skills were not executed end to end.

For the separate-change restoration correction, manual guidance review confirmed that the recorded complete origin takes precedence in the define route and reconciliation. Blueprint and project validation, Vale, CSpell and Markdownlint passed; installed and blueprint copies match. The prior full suite passed 687 tests with 7 skips before this guidance-only correction; skills were not executed end to end.
