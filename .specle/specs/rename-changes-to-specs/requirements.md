# Requirements: Rename changes to specs

## Introduction

“Change” currently names both a general managed work item and a specific kind, making workflow instructions ambiguous. Specle will use “spec” for the general unit of work and retain change as a kind.

## Requirements

### 1. Establish the terminology

**User story:** As a Specle user, I want one unambiguous umbrella term for work so that instructions clearly distinguish a spec from its kind.

1. Specle SHALL describe every managed unit of work as a spec, including change, bugfix, refactor and spike kinds.
2. Specle SHALL retain `change`, `bugfix`, `refactor` and `spike` as the existing kind values and preserve their lifecycle meaning.
3. Specle SHALL distinguish a spec work item from its `spec.md` overview wherever the distinction matters.
4. The terminology SHALL accommodate future kinds without assuming that the current list is exhaustive.

### 2. Move active storage safely

**User story:** As a user with existing work, I want active specs stored under `.specle/specs/` without losing or corrupting my existing records.

1. New projects SHALL use `.specle/specs/` as the active spec store; completed and cancelled specs SHALL remain under `.specle/archive/`.
2. The Specle checkout SHALL be migrated automatically as part of this change, preserving its records, contents, lifecycle status, relationships and dependencies.
3. Migration SHALL preserve active selections and sidecar registrations so they refer to the same work afterward.
4. Since Specle is unreleased, no general migration of other installations is required. The user will update ghbot’s skills and rename its active store separately.

### 3. Align workflows and interfaces

**User story:** As a user or agent, I want Specle commands and guidance to agree on the terminology and store, so workflows continue to operate after migration.

1. Specle SHALL audit all user-facing documentation, all skills and distributed blueprints, policies, steering and project guidance, and update applicable terminology and paths.
2. Specle SHALL update the CLI and internal readers, writers, initialisation, installation, updates and validation to operate consistently with the selected migration strategy.
3. The CLI command `specle changes` SHALL become `specle specs`, and the `changes` skill SHALL become `specs`, including its distributed blueprint, installation inventory and references.
4. Specle SHALL audit other public commands, flags, schema identifiers, record fields and integration references; no legacy aliases or general migration framework are required solely for unreleased installations.
5. Existing schema and API versions SHALL NOT be bumped without explicit user authorisation and justification.
6. This change SHALL preserve unrelated work and existing workflow behaviour unless the user explicitly approves a difference.

### 4. Replace the prepare skill with sidecar definition

**User story:** As a developer, I want to define a bugfix or refactor for later activation without starting or prematurely planning it.

1. Specle SHALL remove the `prepare` skill from installed and distributed inventories and update references and routing accordingly.
2. `define` SHALL support creating named bugfix and refactor specs as well as normal change specs, recording each requested kind with `status: defined`.
3. Defining a sidecar SHALL NOT automatically transition it to `planned`, activate it, register it as locally active, execute its tasks, or replace the selected normal spec.
4. Later named activation SHALL prepare any missing kind-specific prerequisites, advance the sidecar as required and invoke its applicable build workflow, preserving existing selection and concurrent-delivery rules.
5. Review resolution and other callers SHALL route preparation of new sidecars through `define`, without assuming the removed skill exists.

### 5. Verify migration and behaviour

**User story:** As a maintainer, I want evidence that both new and existing projects work, so the terminology migration does not break active work.

1. Verification SHALL cover new installations and the Specle checkout migration with active and archived records.
2. Verification SHALL cover preservation of selections, relationships and dependencies.
3. Verification SHALL exercise representative CLI and lifecycle workflows against the resulting store and confirm distributed guidance is aligned.
4. Verification SHALL cover defined bugfix and refactor creation and their subsequent activation without premature planning or execution.

## Boundaries and open decisions

- No automatic API or schema version bump is authorised.
- Specle is unreleased; the user will handle the separate ghbot update and directory rename. No general migration or legacy compatibility layer is required.
- Changes remain independently defined; conceptual overlap with `refactor-change-record` does not create a dependency.
