# Estimate: Add the syncspecs skill

## T-shirt size

L

## Breakdown

Approximately 1 new managed skill, 8–15 changed or removed source, documentation, guidance and test files, and 7–9 tasks. The change moves a multi-model Git delivery workflow from executable CLI logic to agent guidance, including asynchronous change-request finalization, scoped commits and preservation of unrelated work.

## Confidence

Medium. Git operations and current safeguards have concrete precedent, but client-neutral remote delivery must be expressed through project policy, and exercising skill outcomes requires a realistic agent or controlled scenario rather than tests that merely inspect wording.

## Recommendation

Design the delivery phases, scoped index handling, user authorization boundaries and backend handoff before implementation. Keep the replacement independently usable, without adding a dependency on other queued specs or changing API/schema versions.

## Similar past work

The archived `add-specle-sync` change specifies and implements the existing delivery modes and recovery boundaries. `allow-define-spike` uses a named inventory preview in spike activation.
