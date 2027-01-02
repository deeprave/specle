---
specle_version: "1.0.1"
specle_managed: true
---

# Change Lifecycle

This document is the authoritative lifecycle policy for all changes. Each change's versioned
`.specle/changes/<name>/status.json` (or archived equivalent) records its durable instance state;
skills apply these transitions and must not replace them with local rules. Change status records use `specle://schemas/change-status/1.0`.

## Change names

Use the `change-names` workflow when naming, locating, or enumerating changes.

New change slugs SHOULD be verb-led, such as `add-`, `create-`, `fix-`, or `refactor-`. This is a strong recommendation, not a condition of validity.

## Change independence

Changes are independent by default. A queued or future change must not create a dependency through ordering, conceptual overlap, or anticipated functionality. Record a dependency only for an obvious, already-implemented technical prerequisite or an explicit user decision. Constraints, features, expectations and functionality from a future change must not constrain a change until that future change is implemented.

Before applying or recording a lifecycle transition, consult the invoking skill's `lifecycle` frontmatter declaration.

## States and next skill

`release` is selected change-like work; `docs` is a named sidecar alongside bugfix and refactor. A release has a story, minimal requirements and tasks without a required capability proposal. A docs sidecar has a story and requirements without a required detailed task plan; it preserves `current-change`, registers in `current-sidecars` and follows sidecar first-Build, pause and delivery safeguards. Each proceeds to its kind-specific Build route without normal-change estimate and design prerequisites. These rules take precedence over normal-change-only preparation statements below.

A primary change is selected delivery work. `feature`, `tooling`, and `chore` share the same planning, selection, lifecycle, and delivery rules; `release` follows its own abbreviated preparation. Shared selector, reservation, sidecar, recovery and delivery safeguards apply to every supported primary kind. Read and preserve the selected record's actual kind; do not infer it from `current-change`.

| Status | Meaning | Next |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `defined` | Required work artifact exists but work has not started. | `activate <change-name>` for an unselected change, release, spike, bugfix, refactor, or docs sidecar. |
| `estimated` | Complexity has been assessed. | `design` for M/L/XL; otherwise `tasks`. |
| `designed` | Technical design exists. | `tasks`. |
| `planned` | Required preparation is complete. | `distil` for selected normal or sidecar work; `activate <change-name>` when unselected. |
| `distilled` | Capability impact has been assessed, with a proposal when needed. | `build` when selected; `activate <change-name>` when unselected. |
| `spiking` | A time-boxed investigation is already active. | Continue the investigation; `complete` finalises the spike. |
| `paused` | A spike investigation has been paused for later resumption or hand-off. | `activate` resumes; `sync` synchronises records. |
| `building` | Implementation needs verification or remains incomplete. | `build`, then `verify`. |
| `verified` | Every acceptance criterion and quality gate passed for the current implementation. | `review`. |
| `approved` | Local Specle review passed; external delivery is not necessarily complete. | `commit`. |
| `committed` | Delivery evidence was recorded and completion remains. | `complete`, or named `triage` for external feedback before archival finalisation. |
| `review-findings` | Review found actionable issues that need decisions. | `triage`. |
| `triaged` | Review decisions are recorded and routes are ready. | `resolve`. |
| `complete` | Completion was recorded; archival is performed separately by `sync`. | `complete` until `.completed.json` exists, then `sync`; a valid pause record takes precedence. |
| `cancelled` | Work intentionally ended without asserting delivery. | `sync` for unarchived changes and sidecars; archived records are immutable. |

## Ownership and transitions

| Skill | Required transition |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `define` | Create an unselected change, release, docs, bugfix, refactor, or spike change as `defined`, or refine an explicitly named matching change that has not been activated that remains `defined`. Preserve the existing selection; create an initial task plan for a bugfix, refactor, or release; a docs sidecar has requirements without a detailed task plan but do not register, link, activate, or execute it. Refinement preserves the record's state and `created_at` and updates only `updated_at`. |
| `activate` | The sole writer of `.specle/current-change` except for complete's removal of its matching selection and cancel's matching terminal removal. A selected archived complete record with pending delivery finalisation blocks replacement; an archived cancelled record is terminal and replaceable. Select a named resumable normal change or `defined`/`paused` spike in the local worktree; for a named `defined`, `planned` or `distilled` bugfix or refactor preserve the selector, prepare missing prerequisites, and invoke distil followed by named build. For a normal change, immediately invoke the first missing required estimate → design (for M/L/XL) → tasks → distil stage and set a fully prepared change to `planned` before distillation and build; for a spike, estimate if necessary and conduct the investigation, recording findings and the user-directed disposition of experiments before handing off to commit; Specle record-keeping is not experimental work. |
| `estimate` | Mark the selected normal target `estimated`; a spike retains its `defined` or `spiking` state. Selected S-sized normal work continues to tasks, and M/L/XL work continues to design before tasks and distillation, while a named unselected normal estimate writes only its artifact and retains next `activate`. |
| `design` | Mark the selected change `designed` and continue to tasks; a named unselected normal design writes only its artifact and retains next `activate`. |
| `tasks` | Require a design for M/L/XL work; S-sized work may proceed without one. Mark the selected change `planned`, record the actual completed and total top-level task counts, and retain verification/review state unless the task plan revised implementation scope; named unselected normal tasks retain next `activate`. |
| `build` | On first Build entry for a normal change or sidecar, present an alignment summary and require confirmation unless complete decision-gated project policy explicitly disables it. Valid numeric `first_build_at` identifies prior Build and bypasses only the routine corrective re-entry confirmation; malformed evidence is a status-record defect. Before or with the first implementation change, mark the active change `building`, set verification and review to `stale` if they previously held evidence, and update progress after every completed task. A named committed normal target may likewise be built in place without replacing the active issue. |
| Sidecar preparation | Use the `sidecar-preparation` workflow to reconcile the named sidecar’s kind-specific definition and tasks without execution; activation and Build own commencement and historical delivery links. |
| `verify` | For the selected change, on a clean pass set verification to `passed` and status to `verified`; on failure set verification to `failed` and status to `building`. For a named committed normal target, update only that record: pass becomes `verified` with next `review`; failure remains `building` with next `build`. For a named unselected abbreviated change, update only that record: pass becomes `verified` with next `review`; failure remains `building` with next set to named `build`. A stale or prior selected-change review becomes `not-run` after a new successful verification. |
| `review` | Run only against a verified implementation. Record raw findings in `review-findings.json`. `APPROVE` sets review to `passed` and status to `approved`; `REQUEST_CHANGES` sets review to `findings` and status to `review-findings`. A named non-selected target is updated in place and never replaces the local selection. |
| `commit` | Runs the selected delivery model for an `approved` target. A normal parent discovers candidates only from its own concurrent-delivery relationships, validates reciprocal bugfix, refactor, or docs records, and includes ready linked sidecars by default unless the user chooses separate delivery. Unready work remains active. Every model records applicable delivery evidence and `updated_at`, then moves every delivered member to `committed` for joint archive finalisation. |
| `distil` | After required preparation reaches `planned`, derive a per-change `capabilities.md` proposal, omit it for no impact, and transition to `distilled` before build. Revision refreshes the proposal. Do not alter the current roster or record capability metadata in status. |
| `complete` | For a finished spike, record its outcome without a project commit. For a committed delivery, stage implemented capability changes, generate its summary, and record the eligible change and jointly delivered sidecars as complete. Reconcile pending sections when the work reaches the default branch. Preserve unrelated work and finalise the configured delivery. For an open branch-and-PR delivery, release the matching selection after the initial local hand-off; other models clear it after final delivery. Named completion preserves unrelated selection and work. Leave terminal records for `sync` to archive, without adding an archival commit to the worktree delivery or opening an archival recovery PR. |
| `cancel` | Cancel an explicitly named active or paused target without activation. Preserve unrelated work, reset affected sidecars, remove related refs, branch, links and pause data, and leave the cancelled record for `sync` to archive. |
| `triage` | Consolidate evidence and record decisions at any active planning or delivery decision point without implementation. A completed branch-and-PR change without `.completed.json` may enter triage regardless of its original PR state; follow-up work uses a separate PR. Once `.completed.json` exists, direct further work to a separate change or bugfix. If all findings on a completed change are declined, retain `complete` and return to completion. For planning, investigation, build, verification and approval discussions, preserve the originating lifecycle status and return to that decision point when no action remains; route other decisions to `resolve`. For implementation-review or committed-delivery findings, when all are declined and no follow-up or review-response action remains, record the outcome and hand off directly to verify; otherwise the target becomes `triaged`. Archived records are immutable. |
| `resolve` | Dispatch accepted work without completing the origin. Preserve an early decision point unless a downstream workflow changes it; do not promote planning or build work to approval or delivery. |
| `revise` | Reconcile accepted feedback into eligible active work; it rejects archived targets. |
| `list` | List pending and dependency-context changes with their recorded next stages; completed archives are not pending solely because they retain completion-delivery identity. It never advances state. |
| `status` | Report the selected change's recorded state and next action, plus compact local worktree state; it never advances state. |

## Pre-build revision

`revise` accepts a selected normal change at every pre-build state: `defined`, `estimated`, `designed`, `planned`, and `distilled`. A revision at any of those states resets the record to `defined`, preserves planning artifacts for reconciliation, and resumes at `estimate` without re-running activation or explanation. A revised sidecar resumes at `planned` and distils again. Build applies its separate implementation-alignment choice under the automation policy.

## Invalidation

For verification and review result statuses, `passed` and `failed` are canonical for new records; historical `pass` and `fail` remain equivalent aliases. Do not rewrite existing records solely to change these values. Older installations may not understand newly written `passed` or `failed` results.

Any source, test, task, or accepted-requirement change after a successful verification invalidates
that verification and any review based on it. The next build transition records both as `stale`.
A fresh successful verification resets the review to `not-run`; a fresh review and the applicable delivery operation are required before the change can become `complete`.

For a docs sidecar, `progress.build_complete` records that implementation finished and Verify is next. Build clears it before further implementation and sets it before handing off to Verify; a failed verification clears it. A missing task plan alone does not establish completion.

An active, unarchived change can be suspended and restored at any recorded status. If an active `complete` change has interrupted finalisation, continue its unfinished `complete` steps without restarting the change; archived changes are not reactivated.

Every lifecycle owner that changes an active record's lifecycle status writes numeric Unix-second `updated_at` in the same update. Relationship-only metadata updates do not change `updated_at`. `sync` writes `archived_at` when archiving and preserves `updated_at`; cancellation writes both `updated_at` and `cancelled_at` with its terminal status. Archived records are immutable; a resumed complete operation performs only missing delivery finalisation and synchronisation without rewriting them.

Two narrowly scoped operations are exceptions to archive immutability: shared-control conversion may populate an archived record's owning `project`, and `specle rename` may rename an archive directory. The rename preserves the archive contents and does not rewrite other references solely because the archive name changed. All other archived history remains unchanged.

Build writes numeric Unix-second `first_build_at` exactly once when a normal change or sidecar first enters `building`. It preserves that evidence through revisions and subsequent lifecycle changes. The explicit fresh restart of a detached paused sidecar begins a new local lifecycle and clears the old first-build evidence before its next Build. A sidecar's first Build creates any applicable change-sidecar relationship; that relationship is historical delivery-linking metadata only. `pause` uses `first_build_at` with the local registry to distinguish materially started sidecars from independently resumable unbuilt sidecars.

A valid `.paused.json` suspends a normal parent or sidecar without changing its recorded lifecycle status. Its required recovery evidence is `worktree`, `branch`, `pause_base`, `head`, `phase`, and `stash_ref`; `stash_ref` is either an exact protected ref or `null` for a clean pause. A change records its paused sidecars in `sidecars`; each associated sidecar records only its parent in `change`, a null ref, its own `saved_status`, and `restart_spec`, not peer sidecars. A change records detached sidecar names in `detached_sidecars` solely to protect their separately developed work when it resumes. `cancel` may directly cancel a paused change without activating it; it cleans up related saved work, links and pause data before archival. Lifecycle owners other than `activate`, `pause`, and `cancel` diagnose that marker and stop rather than progressing, replacing or discarding it. Pause and recovery currently operate only in the primary worktree that owns the configured default branch. They use the established short operation-lock protocol.

## Concurrent sidecars

A bugfix, refactor, or docs sidecar first becomes delivery-linked to an active change or release when that sidecar first enters Build. The parent record names the sidecar with its `kind` and `delivery: "with-related-change"`; the sidecar names the parent with `type: "origin"` and the same delivery value. Creation updates both records as one recoverable operation. This relationship is historical delivery-linking metadata, not evidence that a sidecar is active or belongs to a paused parent. Cancellation removes the cancelled target from matching active relationships. `commit` and `complete` discover candidates only from the parent declaration, then validate exactly one matching reciprocal active record; include only the items committed on the delivery being completed, leaving unready or separately delivered work active. They never infer a sidecar from ordering, shared files, or a reverse scan. Sidecars delivered together share completion; a separately delivered committed sidecar completes by name, and `sync` unlinks it from surviving active siblings during archival. Do not inspect or audit which code the user delivered.

## Worktree-local active sidecars

A spike is exclusive of active sidecars in the same worktree. Do not activate a spike while a sidecar is registered, or activate or build a sidecar while a spike is selected. Preserve existing work and local selections when either check blocks the operation.

`.specle/current-sidecars` is a Git-ignored, worktree-local UTF-8 text file containing one valid active sidecar name per line, with no duplicates. A missing file means no locally active sidecars. Before creating it, ensure `.specle/.gitignore` ignores `/current-sidecars`. Without a selected change, at most one sidecar may be registered; reject another registration before modifying status, markers, or the registry. Selecting a change while one sidecar is registered is allowed and does not itself create a relationship. With a selected change, multiple sidecars may be registered. The registry is the sole authority for locally active sidecars and for the sidecars a parent pauses. Durable status and explicit reciprocal delivery relationships describe lifecycle and historical delivery only; never infer activity from them. Never copy the registry between worktrees or infer activity from records elsewhere.

Activation registers a named bugfix, refactor, or docs sidecar when it is commenced; named `build` also registers it before implementation. Read and validate existing entries first, preserve other names, and write updates using a temporary sibling and atomic replacement; report malformed or unreadable registries without overwriting them. Registration is idempotent. Registration represents an activated sidecar; preserve it until completion or explicit local stop. Registration does not select, link, or authorise delivery.

`verify` and `review` retain local activity. `commit` retains entries until completion. The `complete` event removes only the entries of sidecars actually completed, regardless of archive location or delivery path. An unbuilt or merely approved sidecar remains registered. Cancellation does not establish completion, but when it moves a sidecar out of `changes/` it removes its matching `current-change` selection and `current-sidecars` entry. Any workflow that moves a sidecar out of `changes/` must perform the same matching local cleanup; report failures and allow idempotent retry. An explicit user request to stop working on a named sidecar removes its local entry without changing durable status, relationships, other entries, or user files; resuming registers it again. A failed or interrupted operation must report incomplete cleanup and allow an idempotent retry; never claim a registry update succeeded when it did not.

`status` and `list` inspect the registry read-only, reporting registered sidecars and any invalid, missing, archived, terminal, or otherwise stale entries. A stale entry is not an active sidecar or an inferred relationship. Inspectors do not silently remove it. `sync` delivery and check remove and report entries whose change directory no longer exists; its preview does not modify the registry. Do not create a change-sidecar relationship during activation or merely because the records coexist. Create it only at the sidecar's first Build, without auditing which code the user includes in a delivery or automatically stashing or moving work. Sync finalisation may stash and restore work as specified by its delivery workflow. Re-read both records; do not duplicate matching relationships, overwrite conflicts, or leave half a pair on failure.

## Dependency visibility

Active dependency arrays list unresolved explicit prerequisites. During archival, `sync` removes completed names from matching active arrays as part of its scoped synchronisation. `cancel` removes a cancelled name from matching active arrays during cleanup. `list` therefore lists terminal dependency context without treating archived work as pending.

A complete active change without `.completed.json` routes to `complete`; once successful final delivery is recorded in that ignored file it routes to `sync`. Cancelled changes route to `sync` without that file.
