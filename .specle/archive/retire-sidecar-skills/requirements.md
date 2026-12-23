# Requirements: Retire sidecar skills

## Requirement 1: Make define the sole sidecar-definition workflow

The general invocation is `define [<type>] <slug>`; `change`, `bugfix`, `refactor`, and `spike` are supported types, and an omitted type defaults to `change`.

**User Story:** As a developer, I want one workflow to create every spec kind, so that sidecar creation has one authoritative contract and never competes with legacy skills.

### Acceptance Criteria

1. `define` SHALL create `bugfix` and `refactor` records with their complete kind-specific `spec.md` contracts and initial `tasks.md` plans while preserving any selected normal change.
2. A bugfix definition SHALL capture the defect, expected and actual behaviour, reproduction when inferable, intended fix direction, and required regression evidence.
3. A refactor definition SHALL capture current and target state, behavioural invariants, baseline or characterisation evidence, and restructuring approach.
4. Defining either kind SHALL not activate it, register it as locally active, link it to a parent, execute tasks, or advance it beyond `defined`.

## Requirement 2: Retire the managed sidecar skills

**User Story:** As a maintainer, I want obsolete sidecar skill entry points removed, so that agents cannot follow competing creation or preparation paths.

### Acceptance Criteria

1. The packaged and installed `bugfix` and `refactor` skills SHALL be removed from managed inventories and generated indexes.
2. No managed skill, policy, lifecycle route, documentation, or next-action output SHALL invoke, require, or recommend the retired skill names.
3. Installation and update behaviour SHALL retire only the corresponding managed skill directories while preserving unrelated user-owned skills.
4. The next release SHALL retain the retired skills in the skills changelog with *retired* in their version cells, preserving release-time version updates and historical entries.

## Requirement 3: Preserve sidecar safeguards through generic lifecycle owners

**User Story:** As a developer, I want a defined sidecar to retain its specialised safety rules without specialised skill entry points.

### Acceptance Criteria

1. `activate` SHALL prepare a named defined bugfix or refactor from its `define`-created artifacts, preserve normal selection, record first activation, register local activity, and hand off through distil to named build without invoking a retired skill.
2. `build` SHALL enforce bugfix reproduction/regression direction and refactor baseline/invariant direction from the record's kind and task plan.
3. `verify`, review, commit, complete, status, specs, triage, resolve, revise and tracking SHALL retain their applicable non-selected sidecar behaviour without references to retired skills.
4. Existing active and archived sidecar records SHALL remain compatible without archival rewrites.

## Requirement 4: Prove the unified workflow

**User Story:** As a maintainer, I want behavioural evidence for the unified sidecar path, so that removal does not hide a lost safeguard.

### Acceptance Criteria

1. Verification SHALL inspect guidance for definition, activation, named build and verification for both sidecar kinds, and exercise executable CLI and lifecycle behavior including registry and relationship handling. Full agent-driven skill execution is outside this change.
2. Tests SHALL exercise managed installation and update behavior, preservation of project-owned content, and supported generated-index contents without negative-existence assertions.
3. The existing normal-change and spike workflows SHALL retain their behaviour.

## Requirement 5: Complete new definitions before publication

A new definition SHALL be prepared in the hidden sibling directory `.<spec-name>.tmp` and published to its final active spec path only after all required artifacts and valid initial lifecycle state are present. An interrupted preparation SHALL leave the final slug available for a subsequent definition attempt without overwriting an existing spec.

Spec collection discovery SHALL skip entries whose names begin with a period. A shared managed workflow SHALL consolidate existing spec-name rules and discovery guidance without changing valid names. Spike estimation SHALL begin after publication and release of creation locks.
