# Requirements: Configurable alignment policy

## Requirement 1: Capture alignment choices during onboarding

**User Story:** As a project owner using decision-gated progression, I want to choose which routine alignment confirmations remain interactive, so that I can select either cautious collaboration or expedited local delivery.

### Acceptance Criteria

1. When onboarding establishes `decision-gated` progression, it SHALL ask one focused question covering independent choices for post-activation alignment, pre-build alignment, and pre-commit confirmation.
2. Onboarding SHALL record each confirmed choice in `.agents/project/automation.md`.
3. Manual progression SHALL not use expedited alignment behaviour.
4. Missing, incomplete, or legacy automation guidance SHALL preserve all existing mandatory stops.

## Requirement 2: Honour recorded alignment policy

**User Story:** As a developer, I want recorded choices to govern the normal workflow consistently, so that expedited work continues through lifecycle gates without silently weakening safeguards.

### Acceptance Criteria

1. When post-activation alignment is disabled, `activate` SHALL continue its ordinary preparation chain without waiting at the explanation confirmation; otherwise it SHALL retain the current stop.
2. When pre-build alignment is disabled, `build` SHALL retain its alignment summary but continue without a separate confirmation; otherwise it SHALL retain the current stop.
3. When pre-commit confirmation is disabled, a successful review SHALL continue to `commit` without a separate commit-authority prompt; otherwise it SHALL retain the current stop.
4. Every mode SHALL still execute estimate, design, tasks, distil, build, verify, review and commit through their existing owning skills and guards.
5. The policy SHALL not bypass material decisions, verification failures, triage completion, delivery authority, or configured delivery-model prerequisites.

## Requirement 3: Verify expedited boundaries

**User Story:** As a maintainer, I want confidence that expedited progression is deliberate and bounded, so that a project can streamline local delivery without accidental external actions.

### Acceptance Criteria

1. Guidance checks SHALL cover each individual enabled/disabled alignment stop and the all-disabled expedited path.
2. Guidance checks SHALL confirm absent policy preserves current stops.
3. Guidance checks SHALL confirm that push, pull-request creation, merge, and other external delivery actions still require their existing authority.
