# Refactor: terminology and file model

## Current state

Specle currently calls its general managed work item a **spec**, stores active items in `.specle/specs/`, and uses `spec.md` as that item's overview document. It also retains `change` as a `kind` value alongside `bugfix`, `refactor`, and `spike`; future `docs` and `release` kinds are being considered independently. This makes sentences such as “a change's spec” ambiguous, and historical migrations have moved between `current-spec` and `current-change`, `.specle/changes/` and `.specle/specs/`, without a durable procedure for resolving the terminology itself.

The completed `remove-spec-stamp-prefix` change introduced change-oriented names, including `current-change`. The later completed `rename-changes-to-specs` change restored **spec** as the umbrella term and `.specle/specs/` as the active collection while retaining `kind: change`. The cancelled `rename-specs-queued` proposal identified a distinct future need for authoritative current-system specifications, but did not implement it.

## Target state

Establish one explicit, evidence-led terminology model and apply it consistently across user-facing workflow guidance, managed skills and blueprints, CLI commands and output, schemas, Python identifiers, work-item and artifact directories, selectors, capability records, tests, and migration guidance.

The resulting model must distinguish at least:

- the general managed unit of work;
- every lifecycle kind, including the current normal-work kind and future docs/release kinds;
- the overview/definition document currently named `spec.md`;
- active, paused, queued, archived, capability, and future authoritative-specification locations; and
- local selection and sidecar-registration files.

Before any repository-wide rename, this refactor will record a terminology decision table for every ambiguous term, its permitted meanings, canonical machine-readable spelling, user-facing spelling, affected paths, and compatibility/migration treatment. It will choose whether to retain **spec** or **change** for the general unit and whether the current `kind: change` needs a different name; it will not silently assume that a new kind solves the ambiguity.

## Behavioural invariants

- Existing lifecycle, selection, sidecar, archive, delivery, and capability behaviour remains intact unless an explicitly accepted terminology decision requires a compatible interface change.
- A future `docs` or `release` kind is a kind of managed work, not evidence that the umbrella term has already been settled.
- A file and directory name may be changed only after its semantic role, ownership, migration path, and collision behaviour are explicit.
- The product name `Specle` and established external identifiers retain their spelling unless a documented decision directs otherwise.
- Existing active and archived records, selectors, sidecar registries, and capability records remain recoverable throughout any adopted migration.

## Baseline evidence

- `remove-spec-stamp-prefix` renamed `.specle/current-spec` to `.specle/current-change` and made **change** the generic work-item term.
- `rename-changes-to-specs` subsequently made **spec** the generic work-item term, restored `.specle/specs/`, and retained `kind: change`.
- `rename-specs-queued` was cancelled after proposing `.specle/queued/` and reserving `.specle/specs/` for future authoritative specifications.

## Approach

Inventory every current and historical use of `spec`, `change`, `kind`, `definition`, `requirements`, `record`, `current`, `queued`, `archive`, and related filenames. Classify each use by role rather than performing mechanical replacement. Reconcile existing accepted decisions, current capability records, supported migration behaviour, and upcoming kinds. Produce a decision table first, then make only the implementation changes required by that table, with focused outcome tests for each supported workflow and migration path.

## Open questions

- Should **spec** remain the umbrella term, or should **change** return to that role?
- If **spec** remains the umbrella term, should `kind: change` be renamed, and to what stable concept?
- Should `spec.md` retain its name when the surrounding item is also a spec, or should the artifact be renamed?
- Is `.specle/specs/` the permanent active-work collection, or should it be reserved for future authoritative specifications with a separate active-work collection?
- What exact compatibility and migration policy applies to existing local stores and external installations?
- How should CLI, skill, schema, Python, and user-facing names differ when a single word cannot safely serve every role?

## Verification direction

Establish an audited terminology inventory and decision table before changing names. Exercise active and archived discovery, selection, sidecar registration, normal and sidecar lifecycle routes, status and inventory output, capability discovery, and supported migrations in representative worktrees. Validate matching installed and blueprint skills, schemas and generated inventories, then run the required project quality gates.
