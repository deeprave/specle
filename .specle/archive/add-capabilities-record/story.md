# Add capabilities record

## Problem

Work-item records and their archives preserve individual changes, but they do not provide a single current account of the system's capabilities, features and major architectural decisions. Future work should be informed by those established decisions without reconstructing them from individual historical records.

## Intended outcome

Maintain durable capability records in `.specle/capability/`, with one Markdown file for each identified capability. A capability document describes the current implemented features and significant decisions, and is updated or extended when subsequent work changes it. These documents guide future decisions; work-item records and archives retain their separate history.

During design, consult affected capability records and discuss variances or conflicts with the user. The lifecycle runs `distil` after the spec reaches `planned`, including after normal design and tasks or abbreviated sidecar preparation, and before build. Successful distillation transitions the spec to `distilled` whether or not it has a capability impact. When explicitly invoked on a defined spec, `distil` first completes its applicable planning stages to `planned` without replacing an existing selection. It derives a `capabilities.md` proposal from available spec, requirements and design documents, classifying affected capabilities as added, updated or deleted. If there is no capability impact, omit the file. When those documents are revised, refresh the proposal accordingly. Sidecars may omit it when they have no capability impact.

Reuse completed preparation for any spec unless its spec or design has changed and preparation needs revisiting. Activation must handle an already distilled sidecar without calling an ineligible preparation workflow. A sidecar preparation-only hand-off from `distil` returns to `distil` without commencing build; a no-impact result still advances the lifecycle to `distilled`.

During `complete`, apply the final `capabilities.md` to the affected current capability documents before archival. Compare against the current roster: adding an existing capability and deleting a missing capability are conflicts; updating requires an existing capability that differs from the intended outcome. Discuss conflicts with the user. No capability log or extraction date is stored in `status.json`. Extend `syncspecs` to include `.specle/capability/` among the inventory directories it delivers.

Compare each proposal's specific intended changes with the current capability, preserve unaffected content and ask the user when their interaction is ambiguous, without baseline tracking. Recovery of a failed archive operation includes every active status record affected by dependency and reciprocal-link cleanup. The supported status reference in `docs/FRONTMATTER.md` includes `distilled`.

As a separate one-off task for this project, independent of `distil`, scan completed archived specifications from oldest to newest, using their spec, requirements and design documents to identify and classify capabilities. Reconstruct the current capability set by interpreting additions, modifications and deletions in chronological order, then create the appropriate topic Markdown files. Ignore cancelled archives. Historical archives have no recorded capability actions and must not be modified; infer the effects from their documents and available evidence, and discuss unresolved conflicts or uncertainty rather than inventing outcomes.

This feature is independent of `rename-specs-queued`: `.specle/capability/` is separate from the current work-item collection and its proposed rename. Preserve existing work-item and archive histories and unrelated capability records. No capability-specific fields are required in `status.json`; the lifecycle status includes `distilled`. No API or schema version bump is authorised without the user's explicit approval.

## Verification

Exercise distillation after planning, refresh after revision, omission for work with no capability impact, and completion applying the final proposal before archival. Exercise activation of a distilled sidecar and a preparation-only hand-off from distil, including a no-impact sidecar. Verify conflict handling and that cancellation leaves current capability records unchanged. Verify `syncspecs` includes capability files and later work consults them. Verify oldest-first reconstruction from completed archives without modifying archive records.
