# Requirements: Add the syncspecs skill

## Problem

Focused work delivery excludes unrelated spec records, so definitions, revisions and archive moves can remain unsynchronized. The existing Python `specle sync` implements this workflow but ties shared-remote delivery to a specific hosting backend. A managed skill can use Git for repository operations and follow project-defined delivery integrations for remote operations.

## Intended outcome and boundaries

- Provide a managed `syncspecs` skill and remove the `specle sync` CLI command and code exclusively supporting that command. Preserve shared utilities still used by other commands.
- Preserve the functional behavior and safeguards of the existing sync workflow, with backend-specific operations delegated to established project delivery policy rather than hard-coded CLI commands or hosting terminology.
- Do not infer a hosting provider, repository location, change-request interface, remote or delivery model from ambient tools. Use `.agents/project/delivery.json` and `.agents/project/delivery.md` and report missing or unsupported policy rather than inventing it. Use the configured remote as Git does; do not add special treatment for multiple push URLs.
- Do not activate or complete any spec as a consequence of inventory synchronization. Exclude `.specle/current-change`, `.specle/current-sidecars`, `.specle/context.json` and other unrelated files from the delivery commit.
- This change is independent of queued changes. Preserve relevant existing runtime, delivery and security policies; do not bump API or schema versions without explicit user authorisation.

## Functional requirements

1. THE skill SHALL inspect and present additions, modifications, deletions and archive moves within `.specle/specs/` and `.specle/archive/` before delivery, regardless of spec kind or status. A cancellation is an archive move and record update; it requires no special classification.
2. THE inventory commit SHALL include only changes under those two directories. Existing unrelated staged, unstaged and untracked work SHALL be preserved and SHALL NOT be included implicitly.
3. Actual synchronization SHALL require no selected active spec, no active sidecars and the configured default branch checked out. Check for a selected spec first and stop before sidecar registry cleanup when one is selected. Preserve the existing cleanup and reporting of sidecar registry entries whose spec directory no longer exists; remaining active sidecars block synchronization.
4. THE skill SHALL provide a read-only preview of pending inventory paths and planned delivery actions, including a way to identify changes for a named spec. Preview SHALL remain available with active work, make no local or remote changes and preserve existing activation-awareness use cases.
5. THE skill SHALL follow the configured local, local-branch, shared-upstream and upstream-branch delivery models, including optional upstream push where configured. In a branch model, create a unique sync branch from the configured default branch and commit only the scoped inventory. Use direct commit and push behavior for direct models.
6. WHEN a shared remote or change request is required, THE skill SHALL use the project-selected delivery integration and terminology, and SHALL NOT hard-code a particular hosting platform, `gh`, pull-request interface or API. It SHALL use the configured Git remote without special logic for multiple push URLs.
7. WHEN a change request is opened, THE skill SHALL record its delivery identity and sync branch in ignored worktree-local `.specle/sync.json`, retain the sync branch and support a later check. Check SHALL require no selected spec or active sidecars and may run on the recorded sync branch.
8. WHEN a pending request merges, THE skill SHALL finalize according to delivery policy, synchronize the configured default branch, restore unrelated work and remove the tracking file after successful finalization. WHEN the request closes without merge, it SHALL remove the tracking file without auditing the closure. Failures SHALL be reported with enough evidence for manual recovery and SHALL NOT silently discard unrelated work.
9. Local and direct shared-upstream delivery SHALL finalize after the configured merge or push. Branch transitions SHALL preserve pre-existing staged, unstaged and untracked changes using the existing sync handling where necessary; if preservation cannot be performed safely, stop and report rather than discarding or implicitly delivering unrelated work.
10. THE skill SHALL preserve the existing use of a unique `sync/` branch name and automatic merge when supported and selected by the configured branch-and-change-request delivery policy.
11. THE `activate` spike preflight SHALL use the replacement skill's read-only per-spec preview or an equivalent shared interface, and retain its current worktree prerequisite checks. Audit other skills, documentation, CLI help and guidance for references to `specle sync` and update them to the new interface.
12. THE implementation SHALL preserve useful existing sync capabilities and shared code where still used, and remove host-specific sync implementation that is no longer needed without testing absence of removed features.

## Verification direction

Exercise representative local and shared delivery models using disposable Git repositories and controlled backend boundaries. Verify scope, staged and unstaged preservation, active-work and default-branch checks, preview and named-spec behavior, request tracking and finalization, and spike activation integration. Verify project-policy-selected remote behavior without assuming GitHub. Test outcomes rather than particular prose or assertions about removed files.

WHEN a branch switch, merge or synchronization is blocked by unrelated local work, THE skill SHALL use the existing stash-and-restore handling only after the blockage is established, retain staged and untracked work and report failed restoration with the stash retained. It SHALL NOT stash proactively when the operation succeeds without it.

WHEN a change request is created, THE skill SHALL write `.specle/sync.json` immediately before requesting auto-merge, and SHALL retain the record if the auto-merge request fails.
