# Add capabilities record

## Problem

Work-item records and their archives preserve individual changes, but they do not provide a single current account of the system's capabilities, features and major architectural decisions. Future work should be informed by those established decisions without reconstructing them from individual historical records.

## Intended outcome

Maintain durable capability records in `.specle/capability/`, with one Markdown file for each identified capability. A capability document describes the current implemented features and significant decisions, and is updated or extended when subsequent work changes it. These documents guide future decisions; work-item records and archives retain their separate history.

During design, consult affected capability records, identify and account for variances, and classify each affected capability as `ADDED`, `MODIFIED` or `DELETED`. Record those changes in the work item's `status.json`; the precise representation and schema are to be designed. Discuss conflicts with the user and resolve them before build.

Provide an `updatespecs` skill to resolve and apply those capability changes to the durable records. It may be invoked explicitly any time after a work item reaches `approved`. During `complete`, reconcile capability changes that have not yet been synced and invoke `updatespecs` to apply them. Once applied, distinguish synced from unsynced changes so completion does not duplicate work. Extend `syncspecs` to include `.specle/capability/` among the inventory directories it delivers.

As a one-off task for this project, scan archived specifications from oldest to newest, using their spec, requirements and design documents to identify and classify capabilities. Reconstruct the current capability set by interpreting additions, modifications and deletions in chronological order, then create the appropriate topic Markdown files. Historical archives have no recorded capability actions and must not be modified; infer the effects from their documents and available evidence, and discuss unresolved conflicts or uncertainty rather than inventing outcomes.

This feature is independent of `rename-specs-queued`: `.specle/capability/` is separate from the current work-item collection and its proposed rename. Preserve existing work-item and archive histories and unrelated capability records. The status representation is undecided; no API or schema version bump is authorised without the user's explicit approval.

## Verification

Exercise design classification and user discussion of conflicts before build; track multiple capability changes in a work item's status; apply additions, modifications and deletions via `updatespecs`; and confirm completion reconciles pending changes while already-synced changes are not applied twice. Verify that `syncspecs` includes capability files and that durable records guide subsequent work. Verify the one-off oldest-first archive reconstruction yields the final capability set without modifying archived records. Include archived work as a source when eligible and preserve unrelated records.
