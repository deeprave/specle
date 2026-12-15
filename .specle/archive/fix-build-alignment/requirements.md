# Requirements: Align Build confirmation with first entry

## Requirement 1: Confirm alignment on first Build entry

**User Story:** As a developer beginning implementation, I want to review and confirm the specification once before its first Build entry, so that implementation begins from an explicitly aligned plan.

### Acceptance Criteria

1. When a normal change or sidecar has no `first_build_at`, Build SHALL present the existing concise alignment summary and, unless a complete decision-gated policy disables pre-build confirmation, require explicit confirmation before implementation, task completion, or the first `building` transition.
2. The first successful transition to `building` SHALL record `first_build_at` exactly once as a numeric Unix-second timestamp.
3. Decision-gated policy SHALL continue to require this first-build confirmation whenever its pre-build alignment stop is enabled.

## Requirement 2: Do not repeat ordinary alignment after prior Build

**User Story:** As a developer correcting reviewed work, I want Build to resume without repeating a routine confirmation, so that the completed triage, resolution, and revision provide the effective alignment for the corrective task plan.

### Acceptance Criteria

1. When a normal change or sidecar has a valid numeric `first_build_at`, Build SHALL not request the ordinary pre-build alignment confirmation solely because the record returns to `distilled` or `building`.
2. This applies after review findings have been triaged, resolved, and revised, while preserving the revised task plan, all implementation work, verification invalidation, and later verification and review stages.
3. Build SHALL preserve an existing valid `first_build_at` across later lifecycle changes and revisions.

## Requirement 3: Preserve conservative handling of incomplete evidence

**User Story:** As a maintainer, I want missing or invalid history to retain the safe first-entry behaviour, so that a damaged status record cannot silently bypass alignment.

### Acceptance Criteria

1. An absent `first_build_at` SHALL be treated as a first Build entry rather than inferred from status, task progress, review history, or relationships.
2. An invalid non-numeric `first_build_at` SHALL be reported as a status-record defect and SHALL NOT bypass the first-build alignment gate.
3. Focused regression coverage SHALL cover supported first entry and post-triage corrective re-entry. Inspect the guidance for absent or malformed first-build evidence without adding negative regression tests.

## Requirement 4: Continue after all findings are declined

1. When every current finding is declined and no follow-up or review-response action remains, triage SHALL record the decisions and summary and proceed to verification without invoking `resolve`.
2. Triage SHALL preserve review evidence and delivery identity, and verification and any required subsequent review and delivery safeguards SHALL still run.
3. Accepted, varied, skipped, deferred, duplicate, undecided or otherwise action-requiring findings SHALL retain the applicable existing resolution route.
