# Requirements

## Requirement 1: Display the worktree's current spec context

**User Story:** As a Specle user, I want `specle spec` without arguments to show the selected spec and its locally active sidecars, so I can immediately see the worktree's current delivery context.

### Acceptance Criteria

1. `specle spec` without arguments SHALL render the selected spec and its registered sidecars from `.specle/current-change`, or `-` when no spec is selected.
2. When registered sidecars exist, the output SHALL render them beneath the selected spec in a tree form with one sidecar per line, using a final-child branch for the last entry.
3. The command SHALL read the existing worktree-local sidecar registry and preserve its valid entry order. Missing, stale, malformed, or unreadable registry entries SHALL be reported consistently with the existing lifecycle rules and SHALL not be silently repaired.
4. The command SHALL remain read-only and SHALL not select, activate, register, unlink, or otherwise mutate specs or sidecars.

## Requirement 2: Centralise current-spec resolution

**User Story:** As a Specle user, I want optional spec arguments to default consistently to the selected spec, so commands do not duplicate selector handling or require redundant names.

### Acceptance Criteria

1. The CLI SHALL provide one shared resolver for commands whose argument identifies a spec and is optional.
2. An omitted optional spec identifier SHALL resolve through `.specle/current-change`; an explicit identifier SHALL retain current name validation, duplicate detection, active/archive lookup, and diagnostics.
3. When no spec is selected, an operation requiring a spec SHALL fail with an actionable no-selection diagnostic.
4. Commands whose arguments identify capabilities, paths, directories, or other non-spec values SHALL not use the resolver.

## Requirement 3: Separate capability browsing from spec display

**User Story:** As a Specle user, I want a dedicated capability command, so capability discovery and record inspection are clear and do not overload spec display.

### Acceptance Criteria

1. `specle capability` with no argument SHALL list all capability records in a deterministic order.
2. `specle capability <name>` SHALL validate the name and display the corresponding capability record.
3. Missing, malformed, unreadable, or invalid capability records SHALL produce actionable diagnostics without mutating inventory.
4. `specle spec <SPEC>` SHALL display the resolved spec's `spec.md`; it SHALL never identify a capability.
5. Existing `specle spec --spec`, `--requirements`, `--design`, `--capabilities`, `--tasks`, and `--status` behaviours SHALL remain spec-oriented and use the shared resolver when their spec name is omitted.
6. When a requested spec artifact is absent, the diagnostic SHALL name the resolved spec and artifact filename, for example `add-pause-and-resume has no artifact: design.md`.

## Requirement 4: List available spec artifacts

**User Story:** As a Specle user, I want to inspect which artifacts a spec actually has, so I can choose an available view without probing for missing files.

### Acceptance Criteria

1. `specle spec [SPEC] --list` SHALL resolve the explicit or current spec and list its available standard artifact filenames under `<spec> has:`.
2. The listing SHALL include only readable, present standard artifacts in deterministic standard-artifact order and SHALL remain read-only.
3. `--list` SHALL be mutually exclusive with an artifact-selection flag.

## Boundaries

- The established selector is `.specle/current-change`; this change does not create or migrate a `.specle/current-spec` file.
- Capability content and capability-distillation semantics are out of scope; this change only changes CLI browsing and display.
- The change is independent of queued lifecycle, locking, validation, and completeless-delivery work.
