# Requirements: terminology and file model

## Terminology model

1. Establish a decision table defining the canonical meanings and names for the managed work unit, each lifecycle kind, the overview document, selectors, registries, collections and capability records. Record machine-readable names, user-facing names, affected paths and compatibility treatment.
2. Audit current and historical usage across skills, blueprints, CLI, schemas, code, documentation, tests and records before deciding what to change.
3. Apply accepted decisions consistently while preserving the underlying lifecycle, selection, sidecar and delivery behaviour unless an explicit decision changes an interface. Preserve the Specle product name and existing external identifiers unless explicitly decided otherwise.

## Existing installations and records

1. Account for Specle 1.0 installations and existing active and archived specs when choosing names, file layouts and compatibility.
2. Investigate how `specle update` can identify installations and records requiring migration, and whether a dedicated migration skill should perform the migration. Specify detection, user interaction, supported paths, safety and recovery before implementation.
3. Keep existing records recoverable through migration; leave unrelated user-owned content entirely to the user, without reading or modifying it. Do not assume every installation requires migration.

## Verification

Verify the accepted terminology and migration decisions against representative active and archived records, lifecycle and selection workflows, CLI and schema interfaces, managed and installed guidance, and project quality gates.

## Acceptance scenarios

1. For new changes that create `requirements.md`, create `acceptance.md` alongside it. Distil the requirements into concise scenario checklists, each with a scenario description and Given, When and Then statements.
2. Keep `acceptance.md` aligned when its requirements are revised. During verification, check each scenario against evidence and mark it complete only when satisfied; verification passes only when every scenario is checked.
3. Apply the new artifact to future changes. Existing changes without it retain their existing verification process and do not require retroactive migration.

## Primary kinds

1. Use change as the umbrella term for work following a change lifecycle. Replace the current normal-work kind `change` with `feature` and introduce `tooling` and `chore` as primary kinds.
2. Apply the same lifecycle, planning, selection and delivery safeguards to feature, tooling and chore; neither tooling nor chore implies a small change or sidecar.
3. Have the agent determine the kind from the specification and primary purpose of the work. Preserve appropriate behaviour for bugfix, refactor, docs, release and spike.
4. Have the migration agent classify existing `kind: change` records by primary intent, using `feature` where classification is ambiguous.

## Agreed names and upgrade

Rename the managed skills `convert-sdd` to `convert`, `pause-spec` to `pause`, `syncspecs` to `sync`, and `changelist` to `list`, in preparation for future namespacing. Rename the inventory CLI command to `specle list` so it matches the skill. Keep the skills changelog with a previous-name column immediately after the skill name; preserve release history and note renamed skills there.

1. Rename the active collection from `.specle/specs/` to `.specle/changes/`, the overview document from `spec.md` to `story.md`, and the inventory skill and CLI command from `specs` through `changelist` to `list`. Rename the individual-record CLI command from `spec` to `change` and its `--spec` option to `--story`.
2. Provide no legacy compatibility layer after migration. Keep knowledge of old versus new naming in the temporary migration path.
3. Make `specle update` perform necessary installation renames and managed-skill updates, detect whether a migration from version 1 is needed, and install the temporary `migrate-from-v1` skill and migration policy when required. When migration is not required, remove them.
4. Have an agent migrate existing active and archived records using appropriate locks and skip records already migrated. The installed policy guides the user through the inventory migration. Design detection, sequencing and interrupted-operation recovery.
5. After migration, run the validation command; successful validation removes the temporary migration skill, notes that it is no longer needed, and retires the migration policy. Preserve the existing sidecar model, including its newly added kind.
6. Initiative and epic functionality is outside this change.

## Migration safeguards and shared names

1. Every invocation of `specle update` must refuse to proceed while `current-change` is set or `current-sidecars` contains any active sidecar. Do not migrate work mid-flight.
2. Preserve change record names and identities. Resolve change artifacts relative to their change directory, so moving the active collection from specs to changes is transparent. Put shared names and paths in code constants or enumerations where not already defined, with future Mustache blueprint templates in mind.
3. Under appropriate locks, convert active changes individually and move each from specs to changes as conversion proceeds. Rename `spec.md` to `story.md` as the final conversion step for each change. Design an equivalent progress mechanism for archived changes. Skip converted changes and support safe retries after interruption.
4. Read the change specification and required managed record data as needed for classification and conversion. Do not read, modify or otherwise interfere with unrelated user-owned content; the user is responsible for its conversion.

## Migration completion

For update planning, read installed managed metadata permissively enough to handle older or otherwise unfamiliar lifecycle values and fields. Use managed ownership, name and version to plan updates; continue to validate current blueprints and the resulting installation against the current contract. Preserve user-owned content and do not add a general legacy runtime alias.

When retiring managed skills, clean up Claude discovery links only when they match Specle's expected relative target; preserve other links and project-owned files.

1. Apply the no-active-work gate on every `specle update`.
2. For archived changes as for active changes, rename `spec.md` to `story.md` as the final conversion step and use it to identify completion.
3. On retry, execute the normal conversion and skip already completed changes. Report and skip records that cannot be converted so the user can repair them; continue processing other changes.
4. The agent runs the validation command after migration. On successful validation, the command removes the migration skill, notes that it is no longer needed, and retires the migration policy; another `specle update` is not required.
5. Decide additional managed names individually based on the audit, not blanket replacement.

6. Validation must report unconverted changes and retain the migration skill and policy until they have been repaired and migrated.
7. On retry, inspect both the old and new active collections for incomplete changes: a change moved to the new collection with `spec.md` still present remains eligible for normal conversion.
