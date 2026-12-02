# Requirements: Rename specs storage to queued

## Problem

Specle currently uses `.specle/specs/` for unarchived units of work. The user intends to use `specs` for durable, current specifications in a later change. Directory names and worktree-relative paths also need a single authoritative definition instead of repeated string literals and dynamic reconstruction.

## Intended outcome

Store all unarchived work items under `.specle/queued/`, retain completed and cancelled work under `.specle/archive/`, and centralise Specle directory names and reusable worktree-root-relative paths for all code. This is a preparatory rename; creating and maintaining the future authoritative `.specle/specs/` documents is outside scope.

## Scope and boundaries

- Rename the work-item collection to `.specle/queued/` for defined, active and other unarchived lifecycle states, preserving work-item kinds, status, relationships, selection and archive behavior.
- Relocate this project's current work-item collection and align code, skills, policies, documentation, project guidance, blueprints and relevant tests with the new path. Preserve all work records and unrelated worktree changes.
- Establish one authoritative source of Specle directory names and worktree-root-relative paths, including `.specle`, `queued`, `archive` and the name `specs` reserved for the future specifications directory. Use the existing shared `SpeclePaths` abstraction where appropriate rather than creating competing path registries.
- Route all filesystem consumers through the authoritative names and shared precomputed paths. Avoid duplicate path-component literals and repeated ad hoc construction in executable code. A CLI command, schema key, descriptive text or fixture value that happens to use the same word is not automatically a filesystem path constant.
- Preserve existing user-facing CLI behavior unless the user explicitly directs a command or terminology rename. This change does not populate or implement the future authoritative `.specle/specs/` collection.
- The project is unreleased; do not introduce backward-compatibility or external-installation migration machinery for this rename. No project, API or schema version bump is authorized.

## Acceptance criteria

1. All unarchived work-item discovery, reading and lifecycle operations SHALL use the worktree's `.specle/queued/` collection, including defined and active items.
2. Completion and cancellation SHALL continue to use `.specle/archive/`, preserving recorded lifecycle and relationships.
3. The existing project work-item records SHALL be preserved when their collection is renamed.
4. Directory names and worktree-root-relative locations for Specle records SHALL have one authoritative definition, used by filesystem consumers; reusable collection paths SHALL be calculated centrally and not rebuilt ad hoc throughout the code.
5. Managed skills, policies, blueprints, documentation, project guidance and affected tests SHALL reference the renamed work-item collection where applicable.
6. Existing selection, work-item behavior, and unrelated working-tree contents SHALL be preserved; this change SHALL not introduce a version bump or implement authoritative system specifications.

## Verification direction

Use behavior-focused tests for work-item discovery, selection, lifecycle, archiving and synchronization under the renamed collection, including separate worktree roots. Exercise relevant CLI and skill workflows. Inspect executable source for duplicate filesystem path literals and ad hoc construction, distinguishing actual filesystem paths from CLI names or data labels. Do not add tests whose purpose is to assert the absence of the old directory or command.
