---
specle_managed: true
specle_version: "1.0.0"
name: list
specle_group: Coordination
description: >-
  List pending and active Specle changes with next stages.
usage: >-
  Use to inventory unfinished, selected, unselected, or dependent changes and report their recorded next steps; it never changes lifecycle state.
---

# Show changes

Use the `control-directory` workflow before accessing Specle records.

Use the `change-names` workflow when locating or enumerating change records.

Default to the current project's changes. Accept explicitly named registered projects or `--all` for every registered project; do not combine named projects and `--all`. Use `specle list` with the corresponding arguments for consistent filtering, archive selection and output formats. When archives are requested, list the matching archived records using `--archive`, identify them as historical and do not count them as pending work; the active-only enumeration and pending-table instructions below apply to the default active listing. Include the project for multi-project rows. Report unknown projects and unresolved shared ownership without assigning them to the caller. Preserve cross-project dependencies as relationship context without listing foreign changes as matching rows.

Produce a read-only inventory of actionable changes under `.specle/changes/`. Terminal archives are historical evidence, not pending delivery. Do not change
`.specle/current-change`, per-change `status.json` files, change files, or the working tree.

List readable change records without applying naming validation. Show an existing uppercase name with status `invalid`, next action `reconcile`, and a diagnostic; retain its recorded details.

## Short operation locks

Use `--changes --archive` while taking a bounded inventory snapshot, including dependency and archived-name checks. Use the `operation-locks` workflow.

## Workflow

1. Read `.specle/current-change` when present and `.agents/policies/lifecycle.md` first, then any applicable steering override.
   Include the selected active, unarchived normal change regardless of its recorded lifecycle status.
2. Enumerate immediate directories under `.specle/changes/`, ordered by their directory name, and read each `status.json`. Include unarchived changes and sidecars regardless of status, including complete and cancelled records awaiting `sync`.
   Do not treat archived complete or cancelled records as pending work. An archived complete record's original PR is checked only by an explicitly invoked `complete`.
   Compare active and archived names exactly, without case folding. List an exact duplicate once with display status `duplicate`, next `reconcile`, and a diagnostic showing the locations. Do not treat either recorded status as authoritative.
3. For each change, inspect `tasks.md` when present. Count Markdown task boxes at any indentation
   level:
   - no `tasks.md` — report its recorded lifecycle state when available, otherwise **defined**;
   - use checkbox counts only as progress; never infer lifecycle status or completion from them.
4. Report a compact table headed **Pending changes** with **Kind**, **Status**, **Change**, **Size**,
   **Depends on**, **Progress**, and **Next** columns:
   - read `kind` from the matching status record;
   - display the change's directory slug;
   - read the T-shirt size from `estimate.md` when present, otherwise display `—`;
   - read explicit dependencies from the target status record or an `## Dependencies`
     section in `estimate.md`, listing their short change slugs; include known concurrent sidecars as dependency context on their change without changing stored dependencies; otherwise display `—`;
   - use the recorded lifecycle state as the status;
   - report checkbox progress only when `tasks.md` exists; and
   - derive the next skill from recorded lifecycle status, kind, selection, and applicable task context using `lifecycle.md`; unarchived cancelled changes and sidecars use `sync`; complete ones use `complete` until `.completed.json` exists, then `sync`, and unselected defined or planned bugfixes and refactors use `activate`. A valid pause record takes precedence.
5. Read the worktree-local `.specle/current-sidecars` registry under lifecycle policy. Identify valid registered sidecars as locally active independently of whether they are linked for delivery; report invalid, missing, archived, terminal, unreadable, or otherwise stale entries without modifying them. After the table, state the count and identify the locally selected change and its recorded lifecycle status.
   If there are no pending entries, say so directly.

Show known concurrent sidecars as dependency context on their change using the worktree-local active sidecar registry and recorded relationships with existing sidecar records. Treat those relationships as historical and indicative, not as authority for whether a sidecar is active; use the local sidecar registry for activity.

Also include any terminal archived change that is an explicit dependency of a pending change, with `Next` shown
as `—`. Do not count that dependency-context row as pending work.

Task completion alone is not proof that an older change was verified, reviewed, or committed. If the
user asks for a full audit, add a separate **Task-complete changes** section for omitted entries and
label them as requiring historical verification rather than calling them complete.

## Boundaries

- This is an inventory command, not a substitute for `verify`.
- Never activate, archive, edit, or delete a change while listing it.
