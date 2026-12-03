# Requirements: Add capabilities record

## Problem

Individual work items and their archives record why and how changes happened, but they do not provide a consolidated, current account of the system. This makes existing capabilities and significant decisions harder to discover and use when planning later work.

## Intended outcome

Maintain one durable Markdown record per identified capability under `.specle/capability/`, capturing implemented features and consequential decisions. Future work consults and updates these records; work-item and archive records remain historical evidence.

## Scope and boundaries

- During design, consult relevant capability records, identify proposed additions, updates and deletions, and discuss conflicts with the user before build.
- Add `distil` as a lifecycle step for both normal specs and sidecars. Run it after the applicable planning stages reach `planned`, including tasks for normal work and abbreviated preparation for sidecars, before build. When explicitly invoked on a `defined` spec, complete its applicable planning stages to `planned` first, preserving any existing selection. On success transition to `distilled`, even if no capability file is needed. Direct sidecar build must pass through distillation. Derive a per-spec `capabilities.md` from the available spec, requirements and design. Omit the file when there is no capability impact, including for sidecars. Refresh the proposal when those inputs are revised.
- Reuse completed preparation for any spec unless its spec or design has changed and preparation needs revisiting. Activation of an already distilled sidecar must not call a preparation workflow that cannot accept its status. When `distil` requests abbreviated preparation, the sidecar workflow must return to `distil` without starting build; a no-impact result still satisfies the distillation lifecycle step.
- Keep capability proposals separate from the current roster until completion; cancelling a spec must not change the current capability records.
- During `complete`, compare the final `capabilities.md` against the current roster, resolve conflicts with the user, and apply affected capability additions, updates and deletions before archiving the spec. Adding an existing capability and deleting a missing capability are conflicts; updates require an existing capability that differs from the intended outcome.
- When applying a proposal would overwrite or delete an existing edit, preserve it, raise the conflict with the user and recommend a course of action. Do not classify all changed capability files as unrelated.
- Make capability application and archive mutation recoverable together. If application fails before archival succeeds, restore the prior capability files and report the error.
- Include every active status record affected by dependency or reciprocal-link cleanup in the archive mutation's recovery preimages, and restore those records if the mutation fails before archival succeeds.
- Compare each proposal's specific intended changes against the current capability, preserving unaffected content; ask the user for direction when their interaction is ambiguous. Do not introduce baseline tracking.
- Include `distilled` in the supported lifecycle status reference in `docs/FRONTMATTER.md`.
- Do not track capability changes or extraction dates in `status.json`.
- Extend `syncspecs` to include `.specle/capability/` in its scoped inventory delivery alongside its existing work-item and archive directories. Retain its configured delivery model and existing preservation and guard behavior.
- Make capability records discoverable and useful for defining, designing and building later work; revise applicable skills, lifecycle guidance and documentation while preserving project-owned instructions.
- Preserve work-item and archive history, unaffected capability files, and unrelated worktree content. Establish source tracing and the handling of ambiguous source material during design without duplicating entire work-item artifacts.
- Perform a one-off reconstruction for this project: read completed archived work items in chronological order, oldest first, independently of `distil`, examining their spec, requirements and design documents. Establish an appropriate capability classification and create Markdown files for the resulting current capability topics.
- Infer historical `ADDED`, `MODIFIED` and `DELETED` effects from archived documents and available evidence; apply them in order so additions create capabilities, modifications revise them and deletions remove them from the final capability set. Archived work predates capability-action tracking: do not expect such fields and do not add them or modify archived records. Ignore cancelled archives and do not infer that otherwise unimplemented work became current behaviour without evidence; discuss unresolved uncertainty and conflicts.
- `.specle/capability/` is independent of the work-item collection and `rename-specs-queued`; no dependency on that rename is required. Do not introduce an API or schema version bump without explicit user approval. Add `distilled` to the existing lifecycle status enum and schema without a version bump; no capability-specific status fields are required.

## Acceptance criteria

1. THE system SHALL maintain one Markdown document per identified capability under `.specle/capability/`, describing its implemented features and significant decisions.
2. THE design workflow SHALL consult affected capability records, account for variances, and discuss conflicts before build.
3. THE lifecycle SHALL include `distil` after the applicable planning stages reach `planned`, for normal specs and sidecars, before build, and record `distilled` on success. It SHALL derive `capabilities.md` from the available spec, requirements and design; omit it when no capability is affected.
4. WHEN those source documents are revised, THE proposal SHALL be refreshed; sidecars without capability impact MAY omit it.
5. WHEN completing work, `complete` SHALL apply its final `capabilities.md` to current capability records before archival and resolve conflicts with the user.
6. THE comparison SHALL reject additions that already exist, deletions that do not exist, and updates to missing or already matching capabilities.
7. THE workflow SHALL NOT track capabilities or an extraction date in `status.json`; cancelling a spec SHALL NOT alter current capability records.
8. THE `syncspecs` skill SHALL include `.specle/capability/` in scoped inventory delivery.
9. THE one-off reconstruction SHALL process completed archives oldest first, exclude cancelled records and preserve every archive.
10. THE reconstructed capability documents SHALL describe current implemented behaviour, not proposals or unsupported assumptions.

## Verification direction

Exercise distillation, no-impact omission, revision refresh, cancellation, completion applying additions, updates and deletions with conflict handling, and capability-inclusive inventory delivery. Reconstruct from completed historical archives in order and validate against implemented behaviour. Preserve archives and unrelated content.
