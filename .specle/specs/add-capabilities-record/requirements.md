# Requirements: Add capabilities record

## Problem

Individual work items and their archives record why and how changes happened, but they do not provide a consolidated, current account of the system. This makes existing capabilities and significant decisions harder to discover and use when planning later work.

## Intended outcome

Maintain one durable Markdown record per identified capability under `.specle/capability/`, capturing implemented features and consequential decisions. Future work consults and updates these records; work-item and archive records remain historical evidence.

## Scope and boundaries

- During design, inspect relevant capability records and account for intended variances. Classify each affected capability as `ADDED`, `MODIFIED` or `DELETED`; record classifications in the work item's `status.json`. Decide the precise status representation and schema during design.
- Discuss any conflicts with the user and resolve them before build. Do not silently resolve discrepancies or depict unimplemented work as the current capability.
- Add an `updatespecs` skill to resolve and apply recorded capability additions, modifications and deletions to the durable Markdown files. Make it explicitly callable any time after a work item reaches `approved`, including for eligible archived work.
- Update `complete` to reconcile capability changes present on a completing work item that have not been synced and invoke `updatespecs` to apply them. Track applied versus pending changes so re-entry or a prior explicit invocation does not apply a change twice.
- Extend `syncspecs` to include `.specle/capability/` in its scoped inventory delivery alongside its existing work-item and archive directories. Retain its configured delivery model and existing preservation and guard behavior.
- Make capability records discoverable and useful for defining, designing and building later work; revise applicable skills, lifecycle guidance and documentation while preserving project-owned instructions.
- Preserve work-item and archive history, unaffected capability files, and unrelated worktree content. Establish source tracing and the handling of ambiguous source material during design without duplicating entire work-item artifacts.
- Perform a one-off reconstruction for this project: read archived work items in chronological order, oldest first, examining their spec, requirements and design documents. Establish an appropriate capability classification and create Markdown files for the resulting current capability topics.
- Infer historical `ADDED`, `MODIFIED` and `DELETED` effects from archived documents and available evidence; apply them in order so additions create capabilities, modifications revise them and deletions remove them from the final capability set. Archived work predates capability-action tracking: do not expect such fields and do not add them or modify archived records. Do not infer that cancelled or otherwise unimplemented work became current behaviour without evidence; discuss unresolved uncertainty and conflicts.
- `.specle/capability/` is independent of the work-item collection and `rename-specs-queued`; no dependency on that rename is required. Do not introduce an API or schema version bump without explicit user approval. The status-field shape and schema treatment remain to be decided.

## Acceptance criteria

1. THE system SHALL maintain one Markdown document per identified capability under `.specle/capability/`, describing its implemented features and major decisions.
2. WHEN design identifies a new, changed or removed capability, THE work item SHALL classify it respectively as `ADDED`, `MODIFIED` or `DELETED` and record the affected capabilities in `status.json`.
3. THE design workflow SHALL consult affected capability records and account for variances; conflicts SHALL be discussed with the user and resolved before build.
4. THE `updatespecs` skill SHALL resolve and apply recorded capability changes and be callable explicitly any time after the work item reaches `approved`.
5. WHEN completing work with unsynced recorded capability changes, `complete` SHALL reconcile them and invoke `updatespecs` before finalising; already applied changes SHALL NOT be applied twice.
6. THE `syncspecs` skill SHALL include `.specle/capability/` in the set of directories whose records it synchronises, alongside its existing scope.
7. THE records SHALL be discoverable for future work, reflect current implemented behaviour and remain distinct from historical work-item records.
8. THE workflows SHALL preserve unrelated capability records and work-item history and SHALL NOT fabricate implemented behaviour from incomplete evidence.
9. THE one-off project reconstruction SHALL read archived work oldest first, derive and apply additions, modifications and deletions from available historical artifacts, and create classified Markdown records representing the resulting current capability set.
10. THE reconstruction SHALL NOT modify archived work items or depend on capability-action fields that those historical records do not contain.

## Design questions

Define the `status.json` representation for capability changes and sync progress, the applicable schema treatment, how capability conflicts are presented and resolved, and how significant decisions are traced to source work. Do not assume that changes to an existing schema require a version bump; ask the user and justify one if it is considered necessary.

## Verification direction

Use behavior-focused examples of `ADDED`, `MODIFIED` and `DELETED` classifications, conflict discussion before build, explicit `updatespecs` after approval, completion with pending versus already-applied capability changes, idempotent retries, and `syncspecs` delivery of capability records. Exercise later work consulting existing capabilities and preserve unrelated files and historical records. Verify the one-off reconstruction with chronological additions, modifications and deletions, including historical records with no capability-action fields and conflicting or unimplemented evidence.
