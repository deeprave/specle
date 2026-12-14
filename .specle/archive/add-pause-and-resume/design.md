# Design: Pause and resume changed active work

## Overview

`pause-spec` suspends selected normal work in the primary worktree without changing any member `status.json`. It accepts every recorded status while the spec remains active and unarchived; archive location, not status, is the boundary. `.paused.json` is authoritative for suspended presentation and `activate`; full records retain their normal lifecycle state. Temporary `.pause.json` is atomically renamed only after its recovery facts and parent-sidecar facts are established. Every marker records primary-worktree identity, branch, head, base, phase and `stash_ref`; `stash_ref: null` explicitly means a clean pause.

## Parent-sidecar model

Marker relationships are directional: a change marker has a `sidecars` list, while an associated sidecar marker has a singular `change` name. Neither marker uses `members` or a self-parent convention. Without an active selected change, the local registry permits at most one sidecar; activating a change is allowed while that sidecar remains registered and does not itself create an association. Apply this rule consistently to registration, activation and registry diagnostics.

Build writes optional Unix-second `first_build_at` once on each record's first transition to `building`. `.specle/current-sidecars` is the sole authority for locally active sidecars: the suspended set is the selected parent plus each registered sidecar with its own `first_build_at`; the parent itself need not have it. The parent marker owns the list of its paused sidecars. Each associated sidecar marker names only that parent; it never records or validates siblings. Every registered sidecar without `first_build_at` is removed from local activity before pause. The first build of a sidecar establishes any applicable change-sidecar relationship. That relationship remains historical delivery-linking metadata and is never used to infer activity or pause membership.

```json
{
  "$schema": "specle://schemas/pause-marker/1.0",
  "spec": "add-pause-and-resume",
  "suspended": true,
  "lifecycle_status": "distilled",
  "sidecars": ["related-sidecar"],
  "worktree": "/path/to/primary-worktree",
  "branch": "feature/add-pause-and-resume",
  "pause_base": "<commit>",
  "head": "<commit>",
  "stash_ref": null,
  "phase": "ready"
}
```

`stash_ref` is `null` for every associated sidecar marker and for a clean parent pause. When work is protected, only the parent marker records the exact ref. An associated sidecar repeats the parent’s `worktree`, `branch`, `pause_base`, `head`, and `phase`; a mismatch is invalid, not an alternate recovery route. Markers are internal management data: structural discrepancies stop for user-directed diagnosis, repair or recovery rather than automatic substitution. Pause forms the marker snapshot from the registry before clearing it. Parent recovery validates its frozen sidecar list, kinds, and started-sidecar evidence, then restores the registry from it; it never scans relationship metadata to add or exclude sidecars.

Each associated sidecar marker also retains its own saved status and starting `spec.md` so its record is discoverable while its files are held in the change ref and it can be recreated fresh without consulting that ref. On detachment, the change marker records the sidecar in `detached_sidecars` as historical recovery evidence, removes it from `sidecars`, and retains its ref. On change recovery, check the detached sidecar against changes on the current target and preserve its independently developed work; resolve conflicts in its favour. The current sidecar marker is ignored by Git and must remain untouched.

## Pause and resume flow

```text
pause-spec in primary worktree
  identify parent + registered started sidecars
  release unbuilt registered sidecars
  stop if parent-and-sidecar work cannot be separated from unrelated work
  create .pause.json markers and optional exact protected refs
  atomically publish .paused.json markers
  clear current-change/current-sidecars; switch to configured default branch

activate <parent> in primary default-branch worktree
  detect parent marker before ordinary preflight
  verify its parent-owned paused-sidecar set
  refresh origin/main for remote models, otherwise resolve local target
  rebase non-default contexts; apply optional exact refs
  preserve conflicts for explicit resolve, abort or user-directed restart
  remove markers/retired refs; restore selector and merge recovered sidecars into the existing registry; continue normal routes

activate <sidecar> in primary default-branch worktree
  validate only its parent-owned marker relationship, then detach the named sidecar
  remove the sidecar from the parent list and remove its marker/link
  activate the sidecar independently without applying the former parent ref
```

For a clean pause, the marker is authoritative: use its recorded branch or head to locate the preserved status rather than comparing with default-branch contents. Restore and rebase the branch, then continue the recorded lifecycle state without a status allowlist. A missing recorded protected ref makes resumption unrecoverable: issue a prominent warning that the saved work is lost and restart as a brand new spec rather than silently falling back to default-branch state.

Pause-time base commits are evidence, never frozen rebase targets. A sidecar detachment deliberately leaves the former parent’s protected ref with that parent; it never applies or transfers it. Neither flow resets, force-switches, discards, auto-resolves, re-applies a ref, or silently chooses another branch/ref/member.

## Direct cancellation

Cancellation handles an explicitly named active or paused change without requiring activation. For active work, use pause-like inspection and, when useful, a temporary snapshot to identify and preserve work during cleanup; do not expose this as a separate pause request. Git does not establish ownership of changes, so ask the user to resolve ambiguous worktree changes and preserve unrelated work. Before deleting change-owned refs or a branch, retain each affected sidecar spec and plan, reset its status to defined including clearing first_build_at and all lifecycle progress, and unlink it for independent activation. Unlink dependencies and sidecars and remove the change-owned stash or protected ref and branch. Write the cancelled status durably before removing the temporary cancellation recovery record, then remove remaining pause records and temporary recovery data and archive. If interrupted at any point, retain either the recovery record or cancelled status so cancellation can be resumed; never archive a partially cleaned change.

## Lifecycle and reporting

Marker-backed normal work is validly suspended with next action `activate`, distinct from spike `status: paused`. A shared reporting helper combines local marker semantics with parent-owned paused-sidecar validation, so `spec --status`, `specs`, and `status` all render suspension or activation only for the same valid state and otherwise report the same no-mutation diagnostic. Every applicable CLI surface and lifecycle owner either presents/routes that state or diagnoses it without mutation. `pause-spec` clears the matching selector and sidecar registry; parent activation restores them after complete recovery.

Only the primary worktree owning the default branch is supported. Alternate-worktree pause/resume is deferred to `support-control-plane`; lock protocol is deferred to `add-spec-locking`.

## Test strategy

Use disposable Git repositories for first-build evidence and historical link creation, registry-derived sidecar selection, clean/no-stash and parent-owned exact-ref pauses, atomic publication, reporting when records are stashed, marker-first parent recovery and sidecar detachment, frozen parent-list completeness and parent-sidecar recovery-evidence agreement, registry/selector recovery, primary-worktree scope, fresh-target rebases, conflicts, shared semantic and parent-owned marker reporting across every applicable `specle` CLI surface, and unrelated-work preservation. Run focused tests, then `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, and `uv run ty`.

The `spec <name> --status` artifact view is an applicable reporting surface: it augments the durable status with `suspension: suspended` for a valid marker, or a `pause_marker_diagnostic` without offering recovery for an invalid marker. It uses the same helper as the other reporting surfaces.
