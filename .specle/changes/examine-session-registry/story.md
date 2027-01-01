# Refine session registry and project ownership

## Problem

Session records include `client` and `state`, although neither is needed to associate a change with a session and worktree. Changes and session records also need to identify their project when a Specle control plane is shared across projects.

## Intended outcome

Remove `client` and `state` from the session registry and its interfaces. Record project ownership consistently in session and change records, while allowing existing records in a project-owned control directory to omit the project when it is implicit.

## Scope and boundaries

- Keep the session registry flat and retain globally unique change names across the control plane. One change belongs to one project.
- Always populate `project` in newly written session and change records. In a project's own control directory, records missing it remain valid and refer to the current project. In a control plane shared across projects, both record types require it.
- Convert existing local active and archived changes into the shared control plane, assigning the correct project and removing completed local copies. Preflight reports collisions and stops before any records move; the user resolves them locally with `specle rename <old> <new>` and reruns initialisation. Active renames update applicable live references, while archive renames disregard other references.
- Provide `specle rename <old> <new>` as a general active and archive change operation. Reject a paused target and, in shared mode, a target selected in a current-repository Git worktree or registered session worktree; do not modify outside the shared control directory. Complete discovery across projects is deferred to `add-multi-project-support`. Other paused changes do not block rename and users resolve stale saved-work references. Preserve identifiable live associations and archive history. Retain a clearly identified shared duplicate, fill verified missing content from its local copy, and remove the local copy only after its content is safely accounted for.
- Resume interrupted conversions, preserve recoverable records and continue attempting independent records after errors; report incomplete items and ask the user how to resolve them. This conversion is the narrow exception allowing archived records to gain their project and, when required, a new directory name.
- Require no selected local work and make clear that other tasks must not use the local control directory during migration. Move whole change directories on the same filesystem where possible and resume interrupted moves; use verified copies across filesystems. Connect the project and, where supported, register it only after all required migration has succeeded and been verified.
- Treat a session ID as an opaque, stable Specle session identity, independent of client-specific conversation identifiers. Switching clients does not itself change the Specle session.
- Retain an existing registered session ID when none is supplied; reject an explicitly different session ID without changing the association.
- Preserve registry coordination and existing user work. The audit found no evidence that changing the shared session lock is warranted.
- Add `specle init --shared <directory>` to create or connect a shared control plane and initialise the current project, including its binding. Share one upgradeable set of managed skills, policies and workflows through project agent guidance. Optional per-skill links support native discovery; on Windows, `--admin` requests elevated symlinks and `--user` selects non-elevated junctions.
- Add the separate explicit command `specle migrate --shared <directory>` for conversion, using the same implementation, safeguards, recovery and applicable link options as shared initialisation.
- Future epics may relate changes across projects; implementing epics remains outside this change.

- Resume an interrupted cross-filesystem copy when both copies match recorded evidence. Preserve all permissions where possible, including supported access-control metadata; do not silently discard or overwrite differing permissions on duplicate records.

- Preserve each migrated change or archive directory’s mtime as the final write to that directory, keeping an existing shared duplicate’s original mtime. Timestamp preservation failures are informational and do not block migration. Leave `status.json` untouched when it already contains the correct project.

Migration preflight rejects all paused local changes and detects foreseeable conflicts across records, auxiliary state, managed guidance and requested links before transfer. Convert verified local managed guidance to the shared copy while preserving project-owned content; finish project-local guidance and binding only after migration succeeds. Keep existing Windows junctions as junctions when refreshing them. Validate supplied session identities and avoid attributing shared sessions to the wrong project.
