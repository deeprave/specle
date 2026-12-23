# Design: terminology and file model

## Overview

Audit existing managed names and roles, centralise shared path and artifact names, then implement the agreed change terminology, kind model, CLI and managed guidance together with a temporary agent-led v1 migration. Preserve change slugs and identities. Initiatives and epics are out of scope.

## Architecture and data

Create a change-local `acceptance.md` alongside `requirements.md` for new records that have requirements, including release and docs changes. It distils those requirements into checklist entries with **Scenario**, **Given**, **When** and **Then** fields. Definition creates it and revision keeps it aligned with requirements. Verification checks scenarios against evidence, records satisfied checkboxes under the change lock, and requires all scenarios to be checked before passing. Existing records without this artifact continue using their existing verification contract; do not create it during migration.

Future refactorings must account for work preserved in Git stashes and other pause refs and avoid changes that would invalidate that work.

Resolve the control directory and worktree-local selectors using the existing path abstraction. Represent shared collection and artifact names and kind values through existing or new constants or enumerations; resolve artifacts relative to their change directory. Use `.specle/changes/` for active changes and retain the archive collection. Rename each overview to `story.md`; keep existing user-owned material outside migration inspection and modification.

A managed terminology inventory and decision table maps each use to its actual role, canonical name and intended handling. Preserve external identifiers unless a specific decision changes them. Give `feature`, `tooling` and `chore` the same primary selection, planning, lifecycle and delivery safeguards; preserve existing sidecar and spike behaviour. Agents classify by primary intent.

`list` replaces the `specs` CLI and names the inventory skill. Rename the other managed skills `convert-sdd` to `convert`, `pause-spec` to `pause`, and `syncspecs` to `sync`. `change` replaces the `spec` CLI, with `--story` for the overview. Update discovery, lifecycle routes, schemas, generated indexes, installation, tests and distributed guidance consistently. Do not add old-interface compatibility aliases. The skills changelog records prior names in a column following each current skill name and preserves historical release entries.

## Update and migration

Use an update-specific reader for installed managed skill metadata that tolerates unfamiliar lifecycle values and additional fields while preserving the ownership, identity and version information needed for planning. Strictly validate the packaged blueprints and final installed guidance; replace incompatible managed documents when appropriate instead of exposing old values as current runtime kinds. Preserve user-owned content and existing symlinked shared guidance. When a managed skill is removed, retire a Claude link only if it is the expected relative link to that skill.

Before every `specle update` operation, including its mutating paths, resolve the target worktree selectors under the applicable short locks and refuse the update while `current-change` is set or `current-sidecars` contains an active sidecar. Release locks for any user interaction and recheck before mutation. Update performs required managed installation renames, detects v1 migration needs and installs a temporary `migrate-from-v1` skill and migration policy when needed. It does not read or alter unrelated user-owned content.

The migration agent examines each required managed record and its overview to classify the existing `change` kind, defaulting ambiguous cases to `feature`. It acquires the appropriate locks, converts the managed record and moves an active change from the old collection to the new collection while retaining its name and identity; it renames `spec.md` to `story.md` last. Archive records use the same final artifact rename as the completion indicator. Retry performs the same operation, inspecting both active collections for moved but unfinished changes and skipping completed changes. Report and skip missing or malformed required records for user repair; continue processing other changes. Do not inspect or modify unrelated user-owned content.

After processing, the agent invokes the installed validation command. Validation reports remaining incomplete changes and preserves the temporary migration skill and policy until all are converted. After successful validation it removes the temporary skill, notes that it is no longer needed, and retires the policy. `specle update` already invokes validation during installation; that invocation must not prematurely retire migration guidance when old or incomplete records remain. A later update that finds no migration necessary removes obsolete migration guidance.

## Failures and reporting

Refuse update with an actionable message before changing installation files if a current change or active sidecar is present. Preserve work when locking, detection, conversion, validation or file operations fail. Report individual unconvertible changes and leave them for the user; report remaining migration state without claiming success. Do not hide ambiguous or conflicting managed records. A completed migration requires successful validation before guidance retirement.

## Capability impact

- **Modified: inventory** — change and list naming, artifact access and migration-aware discovery.
- **Modified: workflow, sidecars and workflow-help** — new primary kinds and terminology while preserving sidecar behaviour.
- **Modified: distribution** — update gating, renamed managed material and temporary migration guidance lifecycle.
- **Modified: spec-operation-locking** — coordinated migration and update checks using the existing lock protocol.
- **Modified: capability-records** — terminology of associated change artifacts without changing the capabilities themselves.

## Verification

Use behavioural tests for supported command and kind routes, target selectors, migrated and partially migrated active and archived records, classification guidance, retry, validation and safe retirement. Verify distributed and installed guidance, names, schemas and path resolution. Do not write negative-existence regression tests. Run pytest, Ruff, formatting, ty and applicable documentation checks.
