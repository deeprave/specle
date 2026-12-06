# Design: Specle reconcile

## Discovery and diagnosis

Expose read-only `specle reconcile list` and `specle reconcile diagnose [<name>]`. Discover existing active and archived directory names without filtering against naming rules, independently of status parsing. Flag invalid names, including names whose lowercase form would not be valid, and preserve their actual spellings for repair. Resolve an omitted name only when exactly one issue is available; otherwise report the need to select a name.

Every listed collision shape, including multiple archived or multiple active copies, must either be diagnosable and repairable or produce an actionable refusal. Do not guess which copy to remove, and do not expose internal exceptions for unsupported remedies.

When renaming one of multiple active copies, require the user to provide the exact active directory name explicitly. Do not treat an automatically selected collision identity as a copy selection.

Diagnosis establishes identity before scoring: distinct work calls for rename. For matching identities, use a deterministic weighted score with status.json and lifecycle progression carrying the most weight, valid recorded review decisions strong weight, capabilities, tasks, design and estimate medium weight, and spec.md the lowest weight. Account for differences and corruption as well as presence; do not infer that larger files or more findings prove a later generation. Recorded update dates are light evidence, not proof of progression or rollback; identical records favour the archive. Filesystem mtimes and sizes are weak supporting evidence and never proof. A valid creation-date conflict is evidence of distinct identities even when kind is unavailable. Invalid dates, digit-limit failures and other corrupt data are reported and discounted; valid JSON remains usable without strict schema compliance. Conflicting evidence and close non-tied scores produce uncertainty. For equal scores use the archive as the tie-breaker, while retaining uncertainty where evidence conflicts. Present a short recommendation and reason, with unique files at risk; do not expose numerical scores or full diffs by default and never automatically delete a copy.

Incorporate usable status progress, verification, review and delivery outcomes at the strongest weight; missing or invalid fields are unavailable. Account for structural changes in shared findings and planning artifacts even when timestamps match or are unavailable. Only assign direction where the evidence supports it; otherwise retain uncertainty instead of guessing which version is newer or better.

Include usable nested `delivery.completion.reference` as delivery evidence. Do not assume that a failed verification or review findings alone establish which copy should win.

Compare valid findings records structurally, including review sources, accepted or varied decisions and in-place revision dispatches as possible evidence of another triage/resolve/revise cycle. Only count valid decision values as decision evidence; do not use finding count or invalid decision values as progression evidence. Where history does not establish ordering, do not assert a rollback; retain uncertainty for undirected differences. Inspect planning artifacts and their differences as scoring inputs. Present a compact artifact comparison table: label the left and right copies, place the higher-scored copy on the left and use the archive on equal scores, then show identical, added/removed line counts, or which side lacks each artifact. Direction of counts is left to right. When content cannot be compared, report that outcome without inventing counts. Do not rely on Git history, network access or agent judgement inside the CLI.

## Remedies

The user explicitly selects `--keep-archive`, `--keep-active`, `--rename-active <new-name>` or `--repair`; no interactive prompt or separate `--yes` is needed. Keep actions retain the complete selected record and remove the other after diagnosis has made unique files at risk visible, then repair the survivor's uppercase name if necessary. Distinct specs are renamed as needed to preserve both. `--repair` performs applicable status and name repairs, including a standalone uppercase active or archived name when its lowercase destination is free, reporting each outcome and any collisions. Rename updates identifiable live references and local selectors; preserve and report ambiguous references. Scan every active spec directory for readable references regardless of its name, including names requiring reconciliation. Status repair infers a source only when exactly one status is usable; it changes only the invalid status and reports when neither side supplies a usable source. Preserve unrelated records, use recoverable operations and refresh affected caches.

When a keep action is selected, report the unique files that action removes, including when the selected action differs from the recommendation; do not require an interactive confirmation.

During other modifying actions, automatically repair detected uppercase archive names only when no duplicate makes the name or its references ambiguous; report repairs and defer ambiguous cases until the duplicate is resolved.

When distinct active and archived specs share a name and the active spec is renamed, update worktree-local selectors that identify active work and links attributable through reciprocal relationship evidence. Preserve and report one-way dependencies or other references that cannot be attributed to the active spec; do not redirect them based on the shared name alone.

Use the same attribution path when the identity evidence is uncertain and the user chooses to rename the active copy. Treat relationships as reciprocal only when their kinds, relationship types, delivery and multiplicity are compatible; reuse existing lifecycle relationship checks where possible. Preserve and report conflicting links.

When archive status or relationship evidence is unavailable, treat matching links as ambiguous like one-way dependencies; preserve and report them instead of assuming the archive has no relationship.

Apply the same attribution path to every active/archive rename regardless of the recommendation. An archived relationship entry with an unusable name or missing type makes the relationship evidence ambiguous; do not require optional fields solely because they are absent.

Remove the previous copy/discard, active-copy and preview-rename switches. Avoid replacing them with other user-facing controls unless the user directs it. Update help, skills and documentation around the final interface.

## Names and inventory

Extend the existing NFC Unicode alphanumeric/combining-mark and single-hyphen rule to require lowercase and an alphanumeric first and last character; retain filesystem and reserved-name restrictions. Apply it to define, rename and central validation and align the managed and installed skills and policy. Reconciliation discovers invalid existing names for reporting and repair even though they cannot be newly created. `specs` and its skill list readable records using actual names without applying case folding or naming validation; a readable uppercase record remains visible with display status `invalid`, a diagnostic and next action `reconcile`. `status` remains a status display, not a diagnostic tool.

## Capability impact and verification

Refresh the inventory capability proposal for discovery, diagnosis, explicit remedies and lowercase names. Verify behaviour with disposable projects, including missing and corrupt records, unequal artifacts, findings evidence, case variants, both keep actions, rename and status repair. Run project quality gates without tests that merely assert removed items no longer exist.

Validation retains all invalid directory entries for case-insensitive duplicate detection. Listing groups exact names and reports `duplicate` before `invalid`.

When relationship attribution encounters an invalid kind, treat it as unavailable evidence, preserve the reference and report the relationship as ambiguous. Preserve the original kind value for display.

## PR review follow-up

Audit the existing scoring weights against their evidence importance, including a meaningful penalty for corrupted artifacts; retain one weighted scoring model. Defer automatic archive name repair when reference inspection reports ambiguity or unreadable records and report the reason. Treat a status-repair source as usable only if its kind and status are usable, without imposing full schema compliance. Extend and reuse the spec-specific SpecRecord artifact interface for reconciliation reads while preserving discovery of invalid names, arbitrary artifact comparisons, and partially valid status evidence.
