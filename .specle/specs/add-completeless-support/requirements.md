# Requirements

## Requirement 1: Keep committed as the active delivery record

**User Story:** As a maintainer, I want a pushed implementation delivery to remain committed rather than needing an archive follow-up, so an implementation pull request does not lose approvals merely to record workflow status.

### Acceptance Criteria

1. The lifecycle, schema, validation, reporting, skills, and correction routes SHALL retain `committed` as an active non-terminal state and SHALL not add a `delivered` status.
2. An initial or corrective implementation commit and push SHALL record applicable delivery evidence and leave every delivered member at `committed` while preserving prior evidence.
3. `commit` SHALL not request auto-merge or otherwise infer that the submitted implementation is final.
4. Local and external review findings for a committed record SHALL continue through triage, resolve, revise, verification, review, and corrective commit without requiring a duplicate spec.
5. Jointly delivered sidecars SHALL retain matching committed delivery evidence until their own valid completion or archive routing.

## Requirement 2: Model delivery evidence safely across repositories

**User Story:** As a maintainer, I want delivery history to represent every repository, branch, and request associated with a spec, so a later delivery or correction does not discard earlier evidence or operate on an ambiguous target.

### Acceptance Criteria

1. Delivery evidence SHALL be structured by repository identity. Each repository entry SHALL retain newest-first histories of associated branches and pull, merge, or equivalent change requests.
2. A spec MAY contain evidence for multiple repositories and multiple branches or requests within one repository. Operations SHALL select evidence by its repository and explicit current context; they SHALL not assume one global branch or request value.
3. Stored repository, branch, request, and commit identifiers SHALL be validated at their boundaries and passed to Git and provider interfaces as data. Malformed, ambiguous, or unsupported evidence SHALL stop the operation with an actionable diagnostic.
4. A corrective delivery SHALL append or promote current evidence without erasing valid prior delivery evidence.

## Requirement 3: Complete committed work for now across delivery models

**User Story:** As a maintainer, I want an explicit operation that safely releases committed work while checking its final delivery state, so I can continue with other work without treating every submission as finally archived.

### Acceptance Criteria

1. `complete` SHALL support local-only, local-branch, local-branch-with-upstream, direct shared-upstream, and branch-and-request delivery models, using model-specific recorded evidence rather than requiring a PR or MR.
2. For a branch-and-request delivery, `complete` SHALL inspect the recorded request without requesting auto-merge. When it is unmerged but currently mergeable with required checks and approvals, it SHALL ask the user for permission before merging it.
3. If provider state, authentication, authority, or request identity is unavailable, `complete` and `archive` SHALL report that state and SHALL neither infer mergeability nor continue manually unless the project policy and the user explicitly authorise a manual route.
4. Whether final delivery is confirmed or remains pending, `complete` SHALL release only its matching current-spec selection and safely return the worktree to the configured default branch, updating it from its upstream when safe; it SHALL not stash, discard, or overwrite obstructing work.
5. On confirmed final delivery, `complete` SHALL apply the current capability proposal and remove only fulfilled explicit dependencies; before confirmation, it SHALL perform neither action.
6. Default completion SHALL retain `status: "committed"`, create no completion record or archive commit, and remain safely repeatable.
7. A committed record with an open branch-and-request delivery MAY be activated again to reinstate its recorded delivery branch for triage or additional work. A merged request SHALL not be reopened; later behavioural work requires a separate spec.

## Requirement 4: Reconcile capabilities only from an intact distillation

**User Story:** As a maintainer, I want completion to apply only the exact capability proposal produced by distil, so it cannot silently reinterpret changed planning or capabilities.

### Acceptance Criteria

1. `distil` SHALL be the sole authorised writer of `capabilities.md` and SHALL record a digest of that proposal and its planning inputs.
2. A spec with a successfully applied capability proposal SHALL maintain a latest-only `capability-merge.json` record and a compact `status.json` summary sufficient to show whether the current proposal has been applied.
3. Before applying a proposal, `complete` SHALL verify the stored digest against the proposal and its planning inputs. On any mismatch, it SHALL stop without capability application or dependency removal and direct the user to `revise` followed by the normal planning replay.
4. A repeated complete with an unchanged, applied proposal SHALL not rewrite capability records. Capability action ordering, conflict detection, and conflict recovery remain deferred to `refactor-specle-validate`.

## Requirement 5: Archive only non-current work with confirmed final delivery

**User Story:** As a maintainer, I want archival to be separate from implementation delivery, so archive records do not create conservative follow-up commits on a reviewed implementation request.

### Acceptance Criteria

1. A new `archive` skill and command SHALL accept one explicitly named non-current committed spec, or every eligible non-current committed spec when no name is supplied.
2. Archive SHALL reject selected, pre-delivery, already archived, and cancelled targets with actionable diagnostics.
3. Archive SHALL determine final-delivery eligibility using the recorded model and repository-scoped evidence. An open request produces an error without mutation; a closed unmerged request requires confirmation, then transfers resumably to `cancel`; a confirmed merged request is eligible for normal archival.
4. The archive-to-cancel transfer SHALL preserve delivery evidence and report any further decision that `cancel` requires; `cancel` remains the owner of cancellation-specific decisions and mutations.
5. For confirmed final delivery, archive SHALL create the immutable terminal `complete` archive record locally, preserve delivery evidence, and neither create a completion record nor push a commit to an implementation request.
6. Archive SHALL not deliver inventory changes itself. `syncspecs` SHALL remain the sole workflow for batching and delivering active-spec and archive inventory changes.
7. Archive retries SHALL be recoverable and SHALL not rewrite an immutable archive.

## Requirement 6: Make committed work and valid actions visible

**User Story:** As a maintainer, I want committed-but-unarchived work to be visible in ordinary inventory, so I can distinguish it from work in progress and terminal history.

### Acceptance Criteria

1. The `specs` skill and `specle specs` text, JSON, CSV, and Markdown output SHALL display active committed records and their available next action clearly.
2. A selected committed record SHALL report `complete` as its next action. A non-current committed record with an open request SHALL report `activate` or `complete`, while a non-current committed record with confirmed final delivery SHALL report `archive`.
3. Status reporting SHALL distinguish open, merged, confirmed non-request delivery, and unavailable delivery state where evidenced, without inferring final delivery from a commit or branch name.
4. Existing inventory and reporting behaviour for other lifecycle states SHALL remain compatible unless deliberately revised by this change.

## Requirement 7: Configure and explain the breaking workflow migration

**User Story:** As a maintainer, I want an explicit legacy-completion preference and clear migration guidance, so existing projects can choose automatic archival without obscuring the new default.

### Acceptance Criteria

1. `onboard` SHALL ask, as part of delivery-policy elicitation, whether complete should perform legacy archival after successful final delivery.
2. The persisted project delivery policy SHALL represent that preference unambiguously. A new or existing overlay with no recorded preference SHALL use the new opt-out default and show actionable onboarding migration guidance.
3. When legacy archival is enabled, complete SHALL reuse archive and then syncspecs according to their declared boundaries; it SHALL not retain a divergent archival or inventory-delivery implementation.
4. Documentation SHALL describe the behaviour as a breaking workflow change rather than an API break.
