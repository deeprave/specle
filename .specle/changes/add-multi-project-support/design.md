# Design: Multi-project support

## Overview

Add a project registry independent of sessions. The existing project name is the durable project key, as directed by the user; checkout locations are separate discovery data. Existing change and session `project` values continue to use that key. Flat active and archive collections retain globally unique change names.

## Architecture and data

A registry service owns one shared-control registry, coordinated by its own cross-process lock and atomic replacement. Logically it maps each validated project name to its known absolute checkout locations; the persisted structure has a format marker and records sufficient to validate names, duplicate locations and malformed data. It is durable shared control state, independent of `.specle/sessions/` and any individual session; do not use session entries as the authoritative project list. Keep checkout location metadata distinct from the key, preserve unrelated records on update, and do not add a second project ID. Project keys must be treated as data rather than interpolated unchecked into filesystem paths.

```text
shared connection -> project registry <- project discovery
worktree -> control resolution -> registered project context -> listing / lifecycle
project registry -> project checkouts -> Git worktrees -> rename selector preflight
```

Register or confirm the project and its known checkout at the successful connection boundary after migration preflight, transfer and verification. Preflight checks registry conflicts before transfer when possible, but does not publish membership early. Existing final-connection retry must handle either registration or binding already present without claiming completion until both are established. Session registration requires existing shared membership and never creates or changes a project registration. Keep registry operations bounded and do not hold project or change collection locks during session registration. Removing a session leaves membership untouched.

Expose registered projects and checkout locations through `specle projects`. Automatic association may only confirm the same proven repository or worktree; a same-name unrelated repository is a conflict requiring explicit resolution, not an implicit merge. A stale or unavailable location remains recorded; do not infer removal from failure. Resolve linked worktrees to their registered repository and project independently of session presence. An ambiguous name, repository association or control binding fails closed with an actionable diagnostic. Project-owned local controls retain single-project compatibility; shared legacy records with missing, invalid or unregistered owners remain unresolved and are never assigned to the caller. A legacy shared installation cannot safely invent a complete project inventory from sessions alone; surface unresolved records and unavailable participants.

## Listing and output

Extend `specle list` and the matching list skill to accept zero or more project names or `--all`, with `--all` mutually exclusive with names. No arguments resolve the current project; named filters must all be registered; a known project with no changes yields an empty result. Apply filtering equally to active and archived records before rendering text, Markdown, JSON or CSV. Multi-project rows include the owning `project`; preserve existing single-project output compatibility where possible. Keep explicit cross-project dependencies and sidecar context identifiable as relationships, without adding foreign changes as matching rows. Report unresolved shared ownership and invalid selectors rather than guessing.

## Ownership and definition

Provide a shared ownership preflight usable by CLI operations and by managed lifecycle workflows. Resolve the worktree's project and compare with every target and relevant selected or registered sidecar before record, selector, worktree, delivery or external mutations. Include paused and archived/recovery paths where their supported operation mutates state; check dependencies and associated changes that the operation would mutate. Fail on foreign, unreadable or unregistered ownership; preserve all existing reservations, lifecycle safeguards and unrelated work. An existing project-owned local record may omit `project`; that exception does not apply to shared unresolved ownership.

`define` defaults to the current project and accepts an explicitly named registered target project. It reads that project's applicable guidance from an available, unambiguous registered checkout before creating the definition; if required context is unavailable, stop. Cross-project definition writes the target key into the new change, observes global collision checks and does not select it, change local selectors or mutate the target checkout. Update the managed blueprint and installed guidance consistently under the project's existing distribution workflow.

## Shared rename safety

For shared rename and reconciliation rename, inspect every registered project and its Git worktrees and selectors as an unlocked preflight. Refuse selected, unavailable or uninspectable worktrees. Accept races between preflight and rename. Rename under the necessary affected collection lock; `specle rename` also locks the destination name. After successful rename, update live change references, capability, context and session associations separately, taking only the necessary lock for each bounded update; report incomplete follow-up without rolling back a successful rename. Never alter shared worktree selectors.

Session clean verifies the worktree belongs to the current Git repository before removing its association. Session close invokes Git first; a successful Git removal validates the removed worktree before the association is removed.

## Errors and recovery

Report invalid or conflicting project keys and associations without replacing records. Distinguish unknown project, unresolved change ownership, unavailable checkout, unreadable selector and incomplete registration; diagnostics identify the affected project/path and safe retry or repair. No checkout or project is silently removed or reassigned. Atomic writes, consistent lock ordering and idempotent connection/session retries preserve pre-existing shared state. Retain recoverable progress if a final connection or session update partially succeeds.

## Capability impact

- **Updated `inventory`:** scoped listing, ownership diagnostics, shared rename preflight and global naming.
- **Updated `isolated-sessions`:** project registration is independent of sessions; session registration requires existing shared membership.
- **Updated `distribution`:** successful shared connection registers project membership at final connection, with retry safety.
- **Updated `workflow`:** project ownership preflight for lifecycle mutations and explicit cross-project definition.

## Test strategy

Use test-first behavioural coverage for concurrent and idempotent registry writes, conflicts and partial retries, project connection without a session, session removal, and linked worktrees, local legacy compatibility and unresolved shared ownership. Exercise current, named, all and empty project listings for active and archived changes across every supported output format, including foreign dependency context. Test lifecycle and selector ownership refusal before mutations, cross-project definition and missing guidance, and global collisions. Use real Git repositories with registered participants and linked worktrees for shared and reconciliation rename, including selected targets and unavailable participants. Run pytest, Ruff check and format, and ty under the repository's configured commands; exercise supported behaviours rather than tests of removed interfaces.

## Accepted review corrections

Shared session registration must resolve the caller’s registered project independently and reject an explicitly supplied or inferred session project that differs before changing an association. A registered foreign worktree is not authority for the caller to operate on its project.

Shared rename and reconciliation rename continue to inspect every discovered worktree. A selector that exists but cannot be inspected, including a dangling symlink, is not an empty selector: preflight must report it and refuse to rename before mutation. Worktree bindings do not narrow the required inspection of registered projects.

Only init and migrate with shared control establish membership. No project management subcommands are included.

## User-directed removal

Remove the unrequested project CLI subcommands, session close option, nested shared-session registration locks, shared reconciliation repair restriction, and additional pending-rename recovery handling. Use `specle projects` for the project list and the current checkout for project context. Session close removes the worktree with Git first; successful removal validates it before deleting the association.

## PR review corrections

Coordinate claims on a destination change name across active and archive operations. Recheck availability while that name is protected; do not hold multiple collection locks together. Acquire each affected change operation lock separately before checking and updating its references. Report Git inspection errors for Git checkouts rather than guessing their project. Compare resolved worktree paths when removing sessions. Keep session-association rename handling simple and avoid a filename/content mismatch after interruption. Extend the existing multi-project CSV assertion to verify both rows and owners.
