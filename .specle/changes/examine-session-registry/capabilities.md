# Proposed capability changes

## Updated: Isolated sessions

New session associations record their project and a stable Specle session identity independent of the agent client. Existing project-owned session records may imply their project; records in a control plane serving multiple projects identify it explicitly and unknown shared ownership is not guessed from the caller. Supplied session and host identities must be nonempty. Re-registering without an ID retains the existing identity; a conflicting supplied ID is rejected without changing the association. The flat per-change registry and shared lock remain. Conversion preserves session associations and updates identifiable live references when an incoming active change is renamed.

## Updated: Inventory

New change records identify their project. A change in its project's own control directory may imply that project when the field is missing. Shared initialisation moves local active and archived directories on the same filesystem where possible, falls back to verified copies, and populates the correct project. It requires no current change or sidecars and exclusive local use until migration completes. It reports normalised cross-collection name collisions that are not clearly established duplicates and stops before any migration or binding change. The user resolves collisions locally with `specle rename <old> <new>`, then reruns preflight. Active renames update applicable live references; archived renames disregard other references.

`specle rename <old> <new>` renames an active or archived record in the resolved control directory. It rejects paused targets; other paused changes do not block rename and users resolve stale references in their saved work. In shared mode it rejects a target selected in a current-repository Git worktree or registered session worktree and does not modify paths outside shared control. Complete discovery of other participating projects is deferred to `add-multi-project-support`. It updates identifiable live references without rewriting unrelated paths. Archive renames preserve historical contents without rewriting other references. Ambiguous source names require explicit selection, and replacement names must not collide. Reconciliation rename follows applicable safeguards while retaining collision disambiguation.

### Scenario: Reconcile a duplicate during conversion

- **WHEN** preflight clearly identifies a local and shared record as the same change
- **THEN** conversion retains the shared record, fills verified missing content from the local copy, and removes the local copy only when its content has been safely accounted for; unresolved differences are reported without overwriting or discarding them

### Scenario: Resume a partial conversion

- **WHEN** conversion is interrupted or one record cannot be read, written or safely reconciled with its destination
- **THEN** Specle retains recoverable evidence, attempts independent records, reports each incomplete migration and asks the user how to resolve it; retry recognises verified progress without overwriting changed destinations

### Scenario: Connect only after migration succeeds

- **WHEN** a project is migrating into shared control and any required record or associated state remains incomplete
- **THEN** the project remains unbound and unregistered, completed directory moves are retained and resumed, and no ordinary local task runs until migration is resolved; after all migration is verified, final connection is recoverable and redundant local copies are cleaned up

### Scenario: Preserve historical archives during conversion

- **WHEN** an archived record is transferred to shared control
- **THEN** Specle assigns its correct project and may rename its directory to resolve a collision while preserving historical content and disregarding other references

## Updated: Managed installation

Shared initialisation connects a project to a single control-plane copy of managed guidance. Project-owned review configuration remains local. Optional per-skill links provide native discovery; Windows supports an explicit elevated symlink mode and a non-elevated junction mode.

Conversion preflights detectable auxiliary-file and link conflicts, retires verified local managed guidance while preserving project-owned content, and defers local entrypoints and binding until final connection. Existing junctions refresh as junctions without conversion, and bootstrap remains idempotent for valid shared paths.

`specle migrate --shared <directory>` explicitly converts a project through the same migration and final connection as `init --shared`, with the same preflight, recovery and applicable link options. Either command can resume a conversion started by the other.

### Scenario: Explicitly migrate to shared control

- **WHEN** a user invokes `specle migrate --shared <directory>` with applicable link options
- **THEN** Specle applies the same conversion, collision checks, recovery and delayed connection as shared initialisation

Source: `examine-session-registry/requirements.md` and `design.md`.

- **WHEN** an interrupted cross-filesystem transfer has matching recorded source and destination evidence
- **THEN** migration resumes without reporting a false collision
- **AND** migration preserves all permissions where possible and reports unsupported or conflicting permission metadata before discarding recoverable local data

### Scenario: Preserve change directory modification times

- **WHEN** a change or archive is migrated or reconciled with a shared duplicate
- **THEN** Specle restores each directory’s original mtime after its final mutation, using the pre-existing shared mtime for a duplicate, and leaves an already-correct status file unchanged
- **AND** an unavailable or unrestorable mtime is reported at info level and does not prevent migration

### Scenario: Preserve Linux default ACLs

- **WHEN** a directory with a default ACL is migrated or compared with a shared duplicate
- **THEN** its default ACL is inspected regardless of `POSIXLY_CORRECT` and preserved or reported as an unreconciled difference

### Scenario: Paused work and rename

- **WHEN** shared conversion preflight finds any paused local change
- **THEN** it reports the paused change and stops before migrating records or binding the project
- **WHEN** a rename targets a paused change
- **THEN** it refuses before modification; other paused changes do not block it and the user resolves stale saved-work references
- **AND** previously recorded recovery evidence remains preserved
