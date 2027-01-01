# Add multi-project support

## Problem

A shared Specle control directory can contain changes and session associations belonging to different projects, but the presence of project fields alone does not provide a complete inventory of participating projects or ensure that operations use the intended project. A project without an active or previously registered session must still be recognisable as a participant. Listing all changes together by default and acting on a change owned by a different project make it difficult to work safely in the current project's context.

## Intended outcome

Provide durable project registration independent of session lifetime; make project membership discoverable even when no sessions exist; and use the current project as the default scope for listing and change operations. Permit explicitly requested multi-project inventories and definition of new changes for another registered project without selecting or commencing that work.

## Scope and boundaries

- Keep active changes and archives in flat control-directory collections. Change names remain unique across the whole control directory, including active and archived records; project names do not create separate change namespaces.
- Register a project when it connects to the control directory, and make session registration establish or confirm its project registration. Session removal or absence does not remove a project or imply that it is not a member.
- Support `list` for the current project, `list <project-name> [<project-name2> ...]` for named projects, and `list --all` for every project in both the CLI and list skill. Include project identity in multi-project results.
- Restrict activation and other change-mutating lifecycle operations to the current project's changes. Explicit cross-project definition is the exception: it creates unselected work owned by the requested registered project and does not change the caller's selection.
- Preserve current single-project behaviour and existing worktrees, selectors, sidecars, reservations, session associations and delivery evidence. Do not infer a missing shared record's project from whichever project happens to read it.
- Do not require an active session to register, list or target a project. A project's registered identity is separate from its checkout locations, which may be unavailable or have multiple worktrees.
- Use participating project registrations to discover each project's Git worktrees before shared rename, including reconciliation rename. Refuse a target selected in any discovered worktree; report unavailable participants rather than claiming the check is complete, and never modify their local selectors.
- Do not introduce a project-to-change index solely for performance, nested per-project change directories, cross-project implementation or delivery, multi-project epics, or an automatic migration of independent project work beyond the compatibility and reconciliation needed for this feature.

## Existing boundary

Existing control-directory and ownership work provides shared record locations and project attribution, and separately addresses transfer of local records and name collisions. This change defines the project registry and the project-scoped behaviour of listing, definition and operations. It is independent of any unimplemented change: use or adapt the facilities actually available when it is built, without assuming a future implementation or changing another change's scope.
