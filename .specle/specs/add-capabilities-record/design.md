# Design: Capability records and distillation

## Overview

Keep current capability documents under `.specle/capability/`. The lifecycle runs `distil` after the applicable planning stages reach `planned`, including tasks or abbreviated sidecar preparation, and before build. `distil` records lifecycle status `distilled` even when no proposal is produced; this is a lifecycle state, not capability-specific status metadata. An explicit invocation on defined work first completes applicable planning to `planned`, without replacing the existing selection. It derives a proposed `capabilities.md` from the available spec, requirements and design. The proposal remains separate from the live roster until `complete` applies it before archival. No capability metadata is stored in `status.json`.

## Workflow

During design, consult relevant capability records and resolve conflicts with the user. At the lifecycle step, `distil` records proposed added, updated and deleted capabilities and their desired requirements and scenarios in `capabilities.md`. Omit the file when there is no capability impact. When `revise` changes the source documents, refresh the proposal. Sidecars without capability impact may omit it.

Preparation is reusable for any spec when complete; revisit it when its spec or design changes. A distilled sidecar can be activated without sending it to a preparation skill that rejects `distilled`. Abbreviated preparation invoked by `distil` is a preparation-only hand-off: establish missing prerequisites and return to `distil` without executing build. Distillation records `distilled` even if the sidecar has no capability impact.

On completion, stage and apply the final proposal together with the archive mutation as a recoverable operation; if application fails before archival succeeds, restore prior capability files. Compare the final proposal with the current roster. Adding an existing capability or deleting a missing one is a conflict. Updating a missing capability or one already matching its intended outcome is not an applicable modification. Report conflicts and resolve them with the user; apply the agreed changes before archiving the spec. Cancellation archives the proposal without changing the roster. Preserve unrelated records and worktree changes. If applying a proposed change would overwrite or delete an existing edit, preserve the edit and explain the conflict to the user with a recommended course of action; do not assume every changed capability file is unrelated.

Capture and restore preimages of all active status records affected by dependency and reciprocal-link cleanup as part of the same recoverable archive mutation. Compare each proposal's specific intended changes with the current capability and preserve unaffected content; request user direction when their interaction is ambiguous. Do not record a capability baseline.

Extend `syncspecs` to include `.specle/capability/`. Later work consults the roster. The roster uses one Markdown document per capability, with a purpose and requirements containing WHEN/THEN scenarios; cite source specs concisely.

## Historical reconstruction

Separately from `distil`, examine completed archive records oldest first and reconcile their spec, requirements and design against later delivered work. Ignore cancelled archives and do not modify any archive. Bring unresolved conflicts to the user.

## Verification

Exercise proposal creation and no-impact omission, refresh on revision, completion and conflict handling, cancellation, and capability-inclusive synchronization. Exercise already distilled sidecar activation, changed planning inputs, and the `distil` preparation-only hand-off for a defined sidecar. Validate the initial roster against chronological historical and implementation evidence. Add `distilled` to the existing status enum and schema without a version bump; add no capability fields to status.
