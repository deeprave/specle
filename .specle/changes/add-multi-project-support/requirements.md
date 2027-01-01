# Requirements: Multi-project support

## Project registration and context

1. A control directory SHALL maintain discoverable project registrations independently of change-session associations. A registered project SHALL remain known when it has no sessions or no changes, and removing a session SHALL NOT remove its project registration.
2. Connecting a project to a shared control directory SHALL establish or confirm its project registration. Registering a shared session SHALL require an existing project registration and SHALL NOT create one. Registration SHALL be idempotent and SHALL preserve other projects and associations.
3. A project's registered key SHALL identify it consistently across its worktrees and shall not be derived solely from the existence of a session or from a mutable checkout path. If a project name or association conflicts with another registered project, Specle SHALL report the conflict rather than silently merging or reassigning ownership.
4. Specle SHALL resolve the current worktree's project context independently of session presence and provide a way to discover registered project names. A temporarily unavailable checkout SHALL NOT by itself unregister its project. If a current or requested project cannot be identified unambiguously, the affected operation SHALL report the problem without guessing.
5. A failed registration or session update SHALL NOT be reported as a completed project/session registration. Any partial result SHALL be reported with enough information for a safe retry; existing project and session records SHALL be preserved.

## Project-filtered listing

1. The `list` skill and CLI SHALL default to changes owned by the current project. `list <project-name> [<project-name2> ...]` SHALL list changes for the named registered projects, and `list --all` SHALL list changes for all registered projects. Explicit project names and `--all` SHALL NOT be combined ambiguously.
2. Unknown or ambiguous project names SHALL produce a clear diagnostic rather than silently falling back to the current project. A registered project with no matching changes SHALL produce an empty result, not an unregistered-project error.
3. Project filtering SHALL apply consistently to active and archived listings and to supported text, Markdown, JSON and CSV outputs. When results span projects, they SHALL identify each row's owning project; machine-readable multi-project results SHALL include that identity.
4. Listing SHALL preserve existing lifecycle, dependency and sidecar context without presenting an unrelated project's change as a matching row. Where an explicit dependency lies outside the selected projects, its relationship SHALL remain visible without misrepresenting the dependency's ownership.

## Project ownership for operations

1. Activation and other supported change-mutating lifecycle operations SHALL act only on changes owned by the current project, except for the explicitly requested cross-project definition described below. A foreign, unknown or unreadable ownership SHALL cause the affected operation to stop with a diagnostic before changing records, selections, worktrees, delivery or external systems.
2. A current selector or active sidecar registration naming a foreign-project change SHALL be reported rather than treated as authority to operate on that change. Worktree-local selectors and active-sidecar registries SHALL remain local to their worktree.
3. The shared control directory SHALL continue to use flat active and archive collections and globally unique change identities. Project scoping SHALL NOT permit duplicate change names across projects or across the active and archive collections.
4. A project-owned single-project control directory MAY continue to interpret an older record without a project field as belonging to that project. In a multi-project control directory, missing, invalid or unregistered ownership SHALL be reported as unresolved and SHALL NOT be inferred from the current caller. Reconciliation SHALL preserve the record for user-directed correction.
5. Before a shared rename, including reconciliation rename, Specle SHALL discover the Git worktrees of every registered participating project and inspect their current-change and current-sidecars selectors. It SHALL refuse to rename a selected target and SHALL NOT modify selectors outside shared control. Registration SHALL retain sufficient project checkout information to perform discovery without requiring an active session. If any registered project or its worktrees cannot be inspected, Specle SHALL report that it cannot establish the precondition rather than claim that all worktrees are clear.

## Define for another project

1. `define` SHALL use the current project by default. When the user explicitly names another registered project, it SHALL create an unselected definition owned by that project, using the same control directory and global change-name rules.
2. Cross-project definition SHALL NOT require that the target project have an active session, SHALL NOT replace the caller's current selection or sidecar registry, and SHALL NOT activate, build, deliver or otherwise mutate the target project's checkout as a side effect.
3. Definition SHALL use the target project's applicable guidance and conventions when they are required. If the necessary target-project context is unavailable or ambiguous, it SHALL report the missing context and stop rather than applying the caller's project policy to the target.

## Compatibility and verification

1. Existing single-project installations and unregistered legacy data SHALL be handled without silently losing records or reassigning ownership. Project registration, session associations, existing selections and project-owned guidance SHALL survive supported upgrades and retries.
2. Verify independent project and session registration, multiple worktrees for one project, projects with no sessions, cross-project worktree discovery and selected-target rename refusal, unavailable participating projects, naming conflicts, project-filtered active and archived output across supported formats, ownership enforcement, cross-project definition, unresolved legacy ownership and globally unique change names.
3. Keep project registrations separate in meaning and lifetime from session associations. An implementation MAY share coordination or registration code, but SHALL NOT use the set of sessions as the authoritative list of projects.

## Session cleanup and rename coordination

1. Session cleanup SHALL validate the associated worktree against the current Git repository before removing an association. Closing a worktree SHALL remove it with Git first and remove its association only after Git succeeds. The session removal CLI SHALL validate existing worktrees against Git and accept the recorded path and revision after successful Git removal.
2. Shared rename and reconciliation rename SHALL inspect registered projects and selectors as an unlocked preflight, accepting races before rename. They SHALL lock only the relevant collection for the rename; `specle rename` also locks the destination name. They SHALL handle capability, context and session updates separately afterward under only the locks needed for each update.

3. `specle rename` and definition creation SHALL coordinate destination-name claims across active and archived changes. Reference updates SHALL use the affected change operation lock separately. Git checkout discovery failures SHALL be reported without guessing a project. Session removal SHALL compare resolved worktree paths and retain revision checks. Session-association rename SHALL avoid leaving an unreadable association after interruption, using a simple approach.
