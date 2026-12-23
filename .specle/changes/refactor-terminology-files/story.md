# Change: terminology and file model

## Current state

Specle currently calls its general managed work item a **spec**, stores active items in `.specle/specs/`, and uses `spec.md` as that item's overview document. It also retains `change` as a `kind` value alongside `bugfix`, `refactor`, and `spike`; `docs` and `release` kinds now also supported. This makes sentences such as “a change's spec” ambiguous, and historical migrations have moved between `current-spec` and `current-change`, `.specle/changes/` and `.specle/specs/`, without a durable procedure for resolving the terminology itself.

The completed `remove-spec-stamp-prefix` change introduced change-oriented names, including `current-change`. The later completed `rename-changes-to-specs` change restored **spec** as the umbrella term and `.specle/specs/` as the active collection while retaining `kind: change`. The cancelled `rename-specs-queued` proposal identified a distinct future need for authoritative current-system specifications, but did not implement it.

## Target state

Establish one explicit, evidence-led terminology model and apply it consistently across user-facing workflow guidance, managed skills and blueprints, CLI commands and output, schemas, Python identifiers, work-item and artifact directories, selectors, capability records, tests, and migration guidance.

The resulting model must distinguish at least:

- the general managed unit of work;
- every lifecycle kind, including the current normal-work kind, docs and release;
- the overview/definition document currently named `spec.md`;
- active, paused, archived and capability locations; and
- local selection and sidecar-registration files.

Before any repository-wide rename, this change will record a terminology decision table for every ambiguous term, its permitted meanings, canonical machine-readable spelling, user-facing spelling, affected paths, and compatibility/migration treatment. The agreed general unit is **change**, and the existing primary kind becomes `feature`.

## Behavioural invariants

- Existing lifecycle, selection, sidecar, archive, delivery, and capability behaviour remains intact except for explicitly accepted terminology and interface changes.
- Existing sidecar behaviour, including docs, remains unchanged.
- A file and directory name may be changed only after its semantic role, ownership, migration path, and collision behaviour are explicit.
- The product name `Specle` and established external identifiers retain their spelling unless a documented decision directs otherwise.
- Existing active and archived records, selectors, sidecar registries, and capability records remain recoverable throughout any adopted migration.

## Baseline evidence

- `remove-spec-stamp-prefix` renamed `.specle/current-spec` to `.specle/current-change` and made **change** the generic work-item term.
- `rename-changes-to-specs` subsequently made **spec** the generic work-item term, restored `.specle/specs/`, and retained `kind: change`.
- `rename-specs-queued` was cancelled after proposing `.specle/queued/` and reserving `.specle/specs/` for future authoritative specifications.

## Approach

Inventory every current and historical use of `spec`, `change`, `kind`, `definition`, `requirements`, `record`, `current`, `queued`, `archive`, and related filenames. Classify each use by role rather than performing mechanical replacement. Reconcile existing accepted decisions, current capability records, supported migration behaviour, and upcoming kinds. Produce a decision table first, then make only the implementation changes required by that table, with focused outcome tests for each supported workflow and migration path.

## Remaining design questions

- How should the migration identify and safely convert every applicable installation, including active and archived changes and managed content?
- What ordering, locking, recovery and user guidance make an interrupted migration safely resumable?
- How should update determine whether migration is required and install or retire the temporary migration skill and policy at the appropriate boundary?

## Verification direction

For future changes with requirements, add `acceptance.md` as a concise scenario checklist distilled from those requirements. Verification checks each scenario against evidence and requires all scenarios to be complete. Existing changes are not retrofitted. Future refactorings must avoid invalidating work preserved in stashes or other pause refs.

Establish an audited terminology inventory and decision table before changing names. Exercise active and archived discovery, selection, sidecar registration, normal and sidecar lifecycle routes, status and inventory output, capability discovery, and supported migrations in representative worktrees. Validate matching installed and blueprint skills, schemas and generated inventories, then run the required project quality gates.

## Released installations and migration

Specle 1.0 has been released, so terminology and file changes must account for existing installations and their active and archived specs. The update process detects when migration is needed and installs a temporary agent migration skill and policy. Establish detection, execution and recovery before implementation; do not assume every installation requires migration.

## Agreed terminology direction

Use **change** as the umbrella term for work following a change lifecycle. The existing normal `kind: change` is to become `feature`; introduce `tooling` and `chore` as additional primary kinds. Feature, tooling and chore use the same primary-change lifecycle, planning, selection and delivery safeguards. The agent determines the kind from the specification and its primary purpose; tooling and chore are not restricted to small work or sidecars. Existing bugfix, refactor, docs, release and spike kinds retain their applicable roles.

A feature adds or changes product behaviour or capabilities; tooling delivers or improves tools used to develop, validate, build, deliver or maintain a product; a chore covers maintenance, configuration or housekeeping. These categories can overlap, so the agent determines the best fit from the specification. During migration the agent classifies each existing change and uses `feature` when the classification is ambiguous.

## Agreed names and migration

Prepare for future namespaced skills by renaming `convert-sdd` to `convert`, `pause-spec` to `pause`, `syncspecs` to `sync`, and the inventory skill and CLI command `changelist` to `list`. Add a previous-name column to the skills changelog without rewriting historical release entries.

Use `.specle/changes/` for active changes, `story.md` for the change overview, `list` for the inventory skill and CLI command, and `change` for the individual-record CLI command; rename its `--spec` option to `--story`. Preserve the current sidecar model, including the newly added sidecar kind.

There is no legacy compatibility layer. `specle update` performs the required installation renames and updates managed skills, determines whether migration from version 1 is needed, and installs migration guidance and the temporary `migrate-from-v1` agent skill when applicable. An installed policy guides the user through agent-led migration of the change inventory. The agent examines existing active and archived records, classifies them by primary intent with `feature` as the ambiguity fallback, and updates them under appropriate locks. Already migrated records are left unchanged. After migration the agent runs the validation command; on successful validation, it removes the temporary migration skill and notes that it is no longer needed, and retires the migration policy. An update that finds no migration necessary removes obsolete migration guidance. Design ordering, detection, interrupted-operation recovery and safe retirement explicitly.

Initiatives or epics are out of scope for this change.

## Migration constraints and progress

Every invocation of `specle update` must refuse to proceed while `current-change` is set or `current-sidecars` contains any active sidecar. It must not attempt to migrate work mid-flight.

Keep change record names and identities unchanged. Refactor managed skills and rename specified managed artifacts; do not rename change records. Resolve change-local artifact paths relative to the change directory, not by hard-coding paths under `.specle`, so the collection rename is transparent. Represent shared names and paths as code constants or enumerations where not already provided, supporting future Mustache blueprint templates.

Migrate each active change under the appropriate locks and move it from the old specs collection to the new changes collection as it is converted. Rename `spec.md` to `story.md` last for each change so the artifact name identifies completed conversion. Handle archived changes with an equivalent progress indicator; design its exact sequence. Leave already converted changes untouched and make interruption and retry safe. Read the change specification and required managed record data to classify and convert it, but do not read, modify or otherwise interfere with unrelated user-owned content; its conversion is the user's responsibility.

## Migration decisions

Update planning must tolerate older or unfamiliar installed lifecycle metadata so a previous release can be upgraded; new blueprints and the resulting installation retain current validation. Retire only matching generated Claude links for removed managed skills, preserving user-owned destinations. The change's capability proposal must cover every affected current capability; apply it only during completion.

The inactive-work gate applies to every `specle update`, not only migration. For archived changes, retain `spec.md` until each conversion is complete; its rename to `story.md` is the final step and signals completion. A retry performs the normal conversion and skips completed changes; it does not require a separate recovery procedure. If a required managed record is missing, malformed or otherwise cannot be converted, report and skip that change for user repair while continuing with other changes.

After processing, run the validation command. On successful validation it removes the migration skill, notes that it is no longer needed, and retires the migration policy. A second `specle update` is not required. Resolve other managed names individually from the audit instead of blanket substitution.

Validation reports any unconverted changes and retains migration guidance until they are repaired and migrated. A retry checks both the old and new active collections: if a change has already moved but still has `spec.md`, normal conversion continues there.
