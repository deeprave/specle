# Requirements

## Requirement 1: Recognise releases as an expedited workflow kind

**User Story:** As a maintainer, I want a release to have its own Specle kind and lifecycle, so release work has durable evidence without being forced through planning steps that do not apply.

### Acceptance Criteria

1. The status schema, enums, lifecycle metadata, validation, and status reporting SHALL recognise `release` as a workflow kind.
2. A release SHALL be selected normal work, not a sidecar, and SHALL remain eligible for the common verification, review, delivery, triage, resolve, revision, and completion routes.
3. A release SHALL skip creation and requirements for `spec.md`, `requirements.md`, and `estimate.md`.
4. Existing `change`, `bugfix`, `refactor`, and `spike` lifecycle behaviour SHALL remain unchanged.

## Requirement 2: Require and adopt a project-local release skill

**User Story:** As a maintainer, I want every release kind to depend on a repository-local release skill, so project-specific release procedures are established before release work starts.

### Acceptance Criteria

1. Before defining or activating a `release` record, Specle SHALL require a repository-local, non-Specle `release` skill.
2. When the local release skill is absent, the release flow SHALL stop before creating or selecting a release record and SHALL explain that project-specific release requirements are not established.
3. The agent SHALL elicit the required release procedure one focused question at a time. At minimum, it SHALL establish:
   - where the version is managed (code, configuration, or manually), whether the agent may update it, and whether each update requires confirmation or an explicit override;
   - which changelogs require updates;
   - whether release notes must be published and, if so, their destination and delivery procedure; and
   - every other activity required to prepare the project's release.
4. The elicitation SHALL also cover the project's artefacts, checks, delivery branch, pull request, tagging, publishing, and any other release-specific obligations that apply.
5. After the user establishes that procedure, the agent SHALL create and validate the repository-local release skill before resuming release definition or activation.
6. The adopted skill SHALL remain project-owned and non-Specle; portable Specle SHALL not infer or package a universal release, tag, publish, or provider procedure.

## Requirement 3: Derive release work from the release skill

**User Story:** As a maintainer, I want a release record to enumerate the activities owned by the release skill, so the task plan is complete and the release workflow has one authoritative source.

### Acceptance Criteria

1. Defining or activating a release SHALL create or complete its durable task plan from the adopted local release skill's release-preparation activities.
2. The task plan SHALL include version selection and validation, version and lockfile updates, managed-document version updates, changelog and documentation work, release preflight, and the configured delivery branch and commit boundary when applicable.
3. Release task enumeration SHALL use a maintained structured contract, not parse Markdown prose at runtime.
4. A release task plan SHALL be inspectable and track progress through the same durable status record used by other workflow kinds.

## Requirement 4: Expedite implementation without weakening quality gates

**User Story:** As a maintainer, I want release work to skip only unnecessary planning and alignment prompts, so a release moves quickly while retaining validation and review.

### Acceptance Criteria

1. Release activation SHALL bypass ordinary spec, estimate, and requirements preparation and proceed to release task execution through its declared lifecycle route.
2. Build SHALL not request the normal implementation-alignment confirmation for a `release` record.
3. Build SHALL retain task-progress recording and verification/review invalidation semantics for releases.
4. Releases SHALL run the configured verification and review stages before an initial delivery commit.

## Requirement 5: Route corrections through the release lifecycle

**User Story:** As a maintainer, I want validation, review, and pull-request feedback on a release to follow explicit correction routes, so a release can be repaired and redelivered without losing its evidence.

### Acceptance Criteria

1. Validation or review findings for a release SHALL support triage, resolve, and revise routing to correct incomplete or incorrect release tasks.
2. A revised release SHALL return to the earliest affected task or build work, then complete fresh verification and review before delivery.
3. Pull-request findings on a committed release SHALL support the same triage, resolve, revise, corrective recommit, and delivery-evidence update loop.
4. A corrective release commit SHALL preserve the original delivery identity and avoid a duplicate release record or pull request unless the configured completion recovery path requires one.

## Requirement 6: Complete releases on their recorded delivery path

**User Story:** As a maintainer, I want a completed release to archive and merge through the same durable path as other delivered work, so the release state is accurate and recoverable.

### Acceptance Criteria

1. Commit SHALL record the configured branch-and-pull-request delivery evidence for an approved release before it becomes `committed`.
2. Complete SHALL archive-finalise the release on its existing pull request, push the archival update, and request auto-merge when the repository permits it.
3. After merge, complete SHALL fast-forward the configured local target branch and clear only the matching release selector.
4. Retryable completion SHALL perform only the first missing phase and SHALL not rewrite immutable archived records.
