# Design: Add Specle polish

## Overview

Correct the project dependency list and refine the distributed `resolve` and `specle` skills. Preserve project-specific control of PR responses and thread resolution.

## Workflow and state

The `resolve` skill reads delivery guidance to determine enabled actions, response timing and whether thread resolution needs a user decision. For before-follow-up timing, respond before dispatch. For after-follow-up timing, dispatch first, retain the review scope and pending response state while work remains incomplete, then respond during reconciliation after completion. No-action decisions can be handled once there is no outstanding follow-up. When reconciliation resumes at approved or committed, allow dispatch of an already-recorded deferred define route after its prerequisites are satisfied; do not permit new decisions or bypass review and delivery gates. Record completed external actions so retries do not duplicate replies or resolutions; report failures and retain retryable work. Keep permissions and user decisions distinct from the skill’s default behaviour.

The `specle` skill uses the installed index for discovery. An overview presents a Mermaid diagram based on the actual lifecycle and identifies relevant skill transitions, including the review loop and kind-specific differences. Show separate no-follow-up returns for locally reviewed work and previously committed delivery. Named help looks up the requested installed skill, reads its guidance via the available provider, and describes its actual purpose and options without executing it. An unavailable name or guidance produces a clear explanation.

The repository and installed runtime ignore rules cover the selectors, top-level JSON, lock and temporary files, and the reviews directory. Existing project rules are preserved when init or update adds missing rules.

## Output and errors

Provide concise Mermaid source for the overview and focused prose for named skill help. If the index, named skill guidance or project review configuration is unavailable, report the missing information without inventing actions. External response or resolution failures remain visible and retryable.

## Capability changes

Update the existing `review` capability’s pull-request thread scenario to reflect configured timing, response and optional resolution; preserve the other review scenarios. Add a discoverable-workflow-help capability for the diagram and named skill help. Update the `distribution` capability to describe runtime ignore rules. Dependency documentation correction does not change a runtime capability.

## Verification

Exercise representative before/after and no-follow-up review flows, retry and user-controlled thread resolution; check named help against installed skill guidance, and compare the diagram with lifecycle declarations. Check dependencies against `pyproject.toml` and run project quality gates. Prefer outcome-focused skill exercises to fragile wording assertions.
