# Design: Configurable alignment policy

## Overview

Let a project in decision-gated mode independently retain or skip three routine confirmations: after activation, before first Build and before the local commit hand-off. Keep all three confirmations enabled unless the project explicitly records a complete set of choices. Manual mode retains its existing stops.

## Architecture

Onboarding collects the progression mode, then for decision-gated mode asks one focused question covering all three independent choices. It retains the answers with the other onboarding answers until it writes `.agents/project/automation.md`. Existing project choices are preserved on refresh unless the owner changes them.

The portable automation policy defines the interpretation and fallback rules. The `activate` and `explain` skills consult the post-activation choice; `build` consults the pre-build choice; `review` and `commit` consult the pre-commit choice. Their blueprint copies and lifecycle guidance describe the same route. A disabled confirmation changes only the corresponding pause: explanation and Build alignment summaries remain visible, and the owning skills and lifecycle transitions still run.

A pre-commit opt-out permits automatic continuation to the `commit` skill and any local action covered by the project policy and user's prior authority. It never grants authority for external writes: the selected delivery model still determines whether an explicit push or PR authorisation is required. If external authority is missing, `commit` presents the concrete delivery action and waits.

## Policy representation and output

Record three explicit, independently readable choices in project automation guidance, for example:

```markdown
- Post-activation confirmation: required.
- Pre-build confirmation: required.
- Pre-commit confirmation: required.
```

Each choice is `required` or `not required`. The portable policy and onboarding use the same names and meanings. Only a complete, unambiguous set under explicitly selected decision-gated mode may disable its individual stops. Missing, partial, conflicting, or unrecognized guidance retains all existing stops; manual or missing mode does not enable expedited progression. The project owner chooses each value; onboarding does not infer a choice from an existing mode.

## Error handling and boundaries

Material design or requirement decisions, verification failures, triage summaries and delivery authorisation retain their existing stops. A pre-build correction routes to revision; first-Build and corrective-Build distinctions remain governed by current lifecycle evidence. A project may explicitly choose all stops to remain required. No current project setting changes merely because the managed guidance updates.

## Capability impact

Update the workflow automation and onboarding capabilities to describe the three project-selected confirmations and their conservative fallback. Update lifecycle planning and delivery descriptions where they currently mandate those confirmations unconditionally. Preserve existing material-decision, quality and external-delivery protections.

## Test strategy

Inspect the managed guidance for onboarding collection and generated guidance, the three independent choices and all-disabled progression, explicit all-required choices, manual and missing or incomplete policy fallback, and the external-delivery authorisation boundary. These are guidance checks, not agent execution tests. Verify blueprint and installed guidance parity, then run project pytest, Ruff and ty gates.
