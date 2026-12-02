# Add the syncspecs skill

## Problem

`specle sync` delivers pending spec inventory records but implements shared-remote handling in Python tied to one hosting backend. Specle workflows should operate through Git and the project's delivery policy, allowing the configured client, CLI or MCP integration to provide the actual remote and change-request operations.

## Intended outcome

Replace the `specle sync` CLI command with a managed `syncspecs` skill. The skill delivers additions, modifications, deletions and archive moves under `.specle/specs/` and `.specle/archive/`, without interpreting individual spec names, kinds or statuses. It stages and commits only those directories and excludes selectors, registries, context and unrelated work.

For delivery and check, stop when a spec is selected before cleaning the sidecar registry. Preserve the current sync workflow's idle and branch guards, read-only preview and per-spec activation awareness, delivery models, handling of unrelated staged, unstaged and untracked work, change-request tracking, completion and recovery boundaries. Use `.agents/project/delivery.json` and applicable delivery policy to determine the target, remote and delivery actions. Git is the common denominator; a project may select its own backend, client and terminology. The portable skill must not require a particular host, CLI, MCP, pull-request terminology or remote URL multiplicity scheme.

For delivery models using a branch, create an isolated uniquely named sync branch from the configured default branch, commit only inventory records and follow the project policy for local merge, shared remote delivery or a reviewable change request. For direct models, use their existing direct commit or push behavior. When delivery finalises, restore the default branch, synchronize it if required, and preserve unrelated work according to the existing sync rules. An asynchronous change request leaves the sync branch and record available for a later check; do not pretend a pending request has merged.

Use the existing ignored `.specle/sync.json` to track a pending change request and its delivery identity. Preserve the current ability to check a pending delivery, remove tracking when the request closes, and complete merged delivery, with backend-specific actions selected by policy rather than hard-coded. Avoid inferring extra behavior from multiple Git push URLs. Replace references to the removed CLI in activation, documentation and guidance, including the spike preflight preview.

## Verification

Exercise the skill's Git-facing workflow in disposable repositories across delivery modes, with controlled remote/change-request fakes or explicit manual skill trials. Cover scoped inventory changes, active-work and branch guards, read-only preview, unrelated-work preservation, pending and closed request handling, and activation integration. Verify backend neutrality and run the project quality gates. Do not add tests whose purpose is merely to assert that removed CLI code no longer exists.

Stash and restore unrelated work only when a switch, merge or synchronization is actually blocked by that work; do not stash proactively.

Record a created change request immediately, before requesting auto-merge, and retain that record if the auto-merge request fails.
